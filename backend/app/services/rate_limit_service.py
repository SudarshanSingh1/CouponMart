import math
from datetime import timedelta

from sqlalchemy import case, delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import APIException
from app.models.rate_limit import RateLimitBucket
from app.utils.datetime_utils import ensure_utc, utcnow


class RateLimitService:
    """Multi-instance safe rate limiter backed by PostgreSQL (and SQLite for tests)."""

    @staticmethod
    def _upsert_and_increment(
        session: Session,
        bucket_key: str,
        window_seconds: int,
    ) -> tuple[int, int]:
        now = utcnow()
        new_expiry = now + timedelta(seconds=window_seconds)
        dialect_name = session.get_bind().dialect.name

        if dialect_name == "postgresql":
            insert_fn = pg_insert
        elif dialect_name == "sqlite" and settings.ENVIRONMENT == "test":
            insert_fn = sqlite_insert
        elif dialect_name != "postgresql":
            raise RuntimeError(
                f"Unsupported runtime database dialect '{dialect_name}'. "
                "Neon PostgreSQL is required."
            )
        else:
            return RateLimitService._fallback_increment(session, bucket_key, now, new_expiry)

        stmt = insert_fn(RateLimitBucket).values(
            bucket_key=bucket_key,
            count=1,
            window_expires_at=new_expiry,
            updated_at=now,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[RateLimitBucket.bucket_key],
            set_={
                "count": case(
                    (RateLimitBucket.window_expires_at <= now, 1),
                    else_=RateLimitBucket.count + 1,
                ),
                "window_expires_at": case(
                    (RateLimitBucket.window_expires_at <= now, new_expiry),
                    else_=RateLimitBucket.window_expires_at,
                ),
                "updated_at": now,
            },
        ).returning(RateLimitBucket.count, RateLimitBucket.window_expires_at)

        row = session.execute(stmt).one()
        session.commit()
        expires_at = ensure_utc(row.window_expires_at)
        retry_after = max(1, math.ceil((expires_at - now).total_seconds()))
        return int(row.count), retry_after

    @staticmethod
    def _fallback_increment(session: Session, bucket_key: str, now, new_expiry) -> tuple[int, int]:
        bucket = session.get(RateLimitBucket, bucket_key)
        if bucket is None or ensure_utc(bucket.window_expires_at) <= now:
            if bucket is None:
                bucket = RateLimitBucket(
                    bucket_key=bucket_key,
                    count=1,
                    window_expires_at=new_expiry,
                    updated_at=now,
                )
                session.add(bucket)
            else:
                bucket.count = 1
                bucket.window_expires_at = new_expiry
                bucket.updated_at = now
        else:
            bucket.count += 1
            bucket.updated_at = now
        session.commit()
        expires_at = ensure_utc(bucket.window_expires_at)
        retry_after = max(1, math.ceil((expires_at - now).total_seconds()))
        return bucket.count, retry_after

    @classmethod
    def enforce(
        cls,
        db: Session,
        *,
        bucket_key: str,
        limit: int,
        window_seconds: int,
        message: str = "Too many requests. Please try again later.",
        error_code: str = "RATE_LIMITED",
    ) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return

        # Commit in an isolated short session so rollbacks cannot erase counters.
        with Session(bind=db.get_bind()) as rl_session:
            count, retry_after = cls._upsert_and_increment(rl_session, bucket_key, window_seconds)

        if count > limit:
            raise APIException(
                message=message,
                status_code=429,
                error_code=error_code,
                headers={"Retry-After": str(retry_after)},
                extra={"retry_after": retry_after},
            )

    @classmethod
    def check_blocked(
        cls,
        db: Session,
        *,
        bucket_key: str,
        limit: int,
        message: str = "Too many failed attempts. Please try again later.",
        error_code: str = "RATE_LIMITED",
    ) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return

        now = utcnow()
        with Session(bind=db.get_bind()) as rl_session:
            row = rl_session.execute(
                select(RateLimitBucket.count, RateLimitBucket.window_expires_at).where(
                    RateLimitBucket.bucket_key == bucket_key
                )
            ).one_or_none()
        if row is None:
            return
        expires_at = ensure_utc(row.window_expires_at)
        if expires_at > now and row.count >= limit:
            retry_after = max(1, math.ceil((expires_at - now).total_seconds()))
            raise APIException(
                message=message,
                status_code=429,
                error_code=error_code,
                headers={"Retry-After": str(retry_after)},
                extra={"retry_after": retry_after},
            )

    @classmethod
    def record_hit(
        cls,
        db: Session,
        *,
        bucket_key: str,
        window_seconds: int,
    ) -> int:
        if not settings.RATE_LIMIT_ENABLED:
            return 0
        with Session(bind=db.get_bind()) as rl_session:
            count, _ = cls._upsert_and_increment(rl_session, bucket_key, window_seconds)
            return count

    @classmethod
    def reset(cls, db: Session, *, bucket_key: str) -> None:
        with Session(bind=db.get_bind()) as rl_session:
            stmt = delete(RateLimitBucket).where(RateLimitBucket.bucket_key == bucket_key)
            rl_session.execute(stmt)
            rl_session.commit()
