from sqlalchemy import Column, DateTime, Integer, String, func

from app.db.base_class import Base
from app.utils.datetime_utils import utcnow


class RateLimitBucket(Base):
    __tablename__ = "rate_limit_buckets"

    bucket_key = Column(String(191), primary_key=True)
    count = Column(Integer, nullable=False, default=0, server_default="0")
    window_expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )
