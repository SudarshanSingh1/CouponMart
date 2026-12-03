import math
from datetime import timedelta
from typing import Optional
from uuid import uuid4

from sqlalchemy import case, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import APIException, EmailConfigurationError, EmailDeliveryError
from app.core.permissions import (
    ROLE_DESCRIPTIONS,
    AccountStatus,
    RoleName,
    get_primary_dashboard_route,
    resolve_permissions,
)
from app.core.security import (
    create_access_token,
    generate_numeric_otp,
    generate_otp_salt,
    generate_refresh_token,
    get_password_hash,
    hash_identifier,
    hash_otp,
    hash_refresh_token,
    mask_email,
    needs_password_rehash,
    normalize_email,
    verify_otp_hash,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.email_verification_code import EmailVerificationCode
from app.models.role import Role, UserRole
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResendVerificationResponse,
    UserOut,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.services.audit_service import record_auth_audit_event
from app.services.email_service import email_service
from app.services.rate_limit_service import RateLimitService
from app.utils.datetime_utils import ensure_utc, utcnow

EMAIL_VERIFICATION_PURPOSE = "EMAIL_VERIFICATION"

# Precomputed Argon2id hash so unknown-email login checks take similar time to real checks.
_DUMMY_PASSWORD_HASH = get_password_hash("CouponMartTimingGuard!2026#Auth")


def serialize_user(user: User) -> UserOut:
    roles = user.role_names
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        is_email_verified=user.is_email_verified,
        email_verified_at=user.email_verified_at,
        account_status=user.account_status,
        roles=roles,
        permissions=resolve_permissions(roles),
        dashboard_route=get_primary_dashboard_route(roles),
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def ensure_roles_seeded(db: Session) -> dict[str, Role]:
    existing_roles = {r.name: r for r in db.execute(select(Role)).scalars().all()}
    created = False
    for role_enum in RoleName:
        if role_enum.value not in existing_roles:
            role = Role(
                name=role_enum.value,
                description=ROLE_DESCRIPTIONS.get(role_enum),
            )
            try:
                with db.begin_nested():
                    db.add(role)
                    db.flush()
                existing_roles[role.name] = role
                created = True
            except IntegrityError:
                pass
    if created:
        existing_roles = {r.name: r for r in db.execute(select(Role)).scalars().all()}
    return existing_roles


def _record_audit_isolated(
    db: Session,
    *,
    event_type: str,
    outcome: str,
    user_id: Optional[int] = None,
    email: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[dict] = None,
) -> None:
    # Roll back any read/lock transaction on `db` first so audit commits safely on the same session
    # without risking cross-connection FK lock deadlocks in PostgreSQL.
    db.rollback()
    record_auth_audit_event(
        db,
        event_type=event_type,
        outcome=outcome,
        user_id=user_id,
        email=email,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
        commit=True,
    )


def register_user(
    db: Session,
    payload: RegisterRequest,
    *,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> RegisterResponse:
    normalized_email = normalize_email(str(payload.email))
    ip_key = hash_identifier(ip_address or "unknown")
    email_key = hash_identifier(normalized_email)

    RateLimitService.enforce(
        db,
        bucket_key=f"register:ip:{ip_key}",
        limit=settings.RATE_LIMIT_REGISTER_IP_MAX,
        window_seconds=settings.RATE_LIMIT_REGISTER_IP_WINDOW_SECONDS,
        message="Too many registration attempts from your network. Please try again later.",
    )
    RateLimitService.enforce(
        db,
        bucket_key=f"register:email:{email_key}",
        limit=settings.RATE_LIMIT_REGISTER_EMAIL_MAX,
        window_seconds=settings.RATE_LIMIT_REGISTER_EMAIL_WINDOW_SECONDS,
        message="Too many registration attempts for this email. Please wait before trying again.",
    )

    email_service.validate_configuration()

    existing_user = db.execute(
        select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()
    if existing_user is not None:
        _record_audit_isolated(
            db,
            event_type="REGISTRATION_FAILED",
            outcome="FAILURE",
            user_id=existing_user.id,
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "duplicate_email"},
        )
        raise APIException(
            message=(
                "An account with this email address already exists. "
                "Please sign in or verify your email."
            ),
            status_code=409,
            error_code="EMAIL_ALREADY_EXISTS",
        )

    now = utcnow()
    password_hash = get_password_hash(payload.password)

    try:
        roles_by_name = ensure_roles_seeded(db)
        buyer_role = roles_by_name[RoleName.BUYER.value]

        user = User(
            full_name=payload.full_name,
            email=normalized_email,
            password_hash=password_hash,
            is_email_verified=False,
            email_verified_at=None,
            account_status=AccountStatus.PENDING_VERIFICATION.value,
            created_at=now,
            updated_at=now,
        )
        db.add(user)
        db.flush()

        db.add(
            UserRole(
                user_id=user.id,
                role_id=buyer_role.id,
                assigned_by=None,
                assignment_reason="Default BUYER role assigned on public registration",
            )
        )

        otp_code = generate_numeric_otp(settings.OTP_LENGTH)
        otp_salt = generate_otp_salt()
        otp_hash = hash_otp(otp_code, otp_salt, user.id, EMAIL_VERIFICATION_PURPOSE)
        expires_at = now + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)

        db.add(
            EmailVerificationCode(
                user_id=user.id,
                code_hash=otp_hash,
                code_salt=otp_salt,
                purpose=EMAIL_VERIFICATION_PURPOSE,
                expires_at=expires_at,
                attempts=0,
                max_attempts=settings.OTP_MAX_ATTEMPTS,
                requested_ip=ip_address[:64] if ip_address else None,
                created_at=now,
            )
        )
        db.flush()

        email_service.send_verification_otp(
            recipient_email=user.email,
            full_name=user.full_name,
            otp_code=otp_code,
            expires_minutes=settings.OTP_EXPIRY_MINUTES,
        )

        record_auth_audit_event(
            db,
            event_type="USER_REGISTERED",
            outcome="SUCCESS",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"assigned_role": RoleName.BUYER.value},
        )
        record_auth_audit_event(
            db,
            event_type="OTP_SENT",
            outcome="SUCCESS",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"purpose": EMAIL_VERIFICATION_PURPOSE},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        _record_audit_isolated(
            db,
            event_type="REGISTRATION_FAILED",
            outcome="FAILURE",
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "concurrent_duplicate_email"},
        )
        raise APIException(
            message=(
                "An account with this email address already exists. "
                "Please sign in or verify your email."
            ),
            status_code=409,
            error_code="EMAIL_ALREADY_EXISTS",
        ) from exc
    except (EmailConfigurationError, EmailDeliveryError):
        db.rollback()
        _record_audit_isolated(
            db,
            event_type="REGISTRATION_FAILED",
            outcome="FAILURE",
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "email_delivery_failed"},
        )
        raise

    RateLimitService.record_hit(
        db,
        bucket_key=f"resend:cooldown:{email_key}",
        window_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )

    return RegisterResponse(
        message="Account created. Please check your email for the 6-digit verification code.",
        email_masked=mask_email(user.email),
        requires_email_verification=True,
        otp_expires_in_seconds=settings.OTP_EXPIRY_MINUTES * 60,
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )


def verify_email_otp(
    db: Session,
    payload: VerifyEmailRequest,
    *,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> VerifyEmailResponse:
    normalized_email = normalize_email(str(payload.email))
    ip_key = hash_identifier(ip_address or "unknown")
    email_key = hash_identifier(normalized_email)

    RateLimitService.enforce(
        db,
        bucket_key=f"verify:ip:{ip_key}",
        limit=settings.RATE_LIMIT_VERIFY_IP_MAX,
        window_seconds=settings.RATE_LIMIT_VERIFY_IP_WINDOW_SECONDS,
        message="Too many verification attempts. Please wait before trying again.",
    )
    RateLimitService.enforce(
        db,
        bucket_key=f"verify:email:{email_key}",
        limit=settings.RATE_LIMIT_VERIFY_ACCOUNT_MAX,
        window_seconds=settings.RATE_LIMIT_VERIFY_ACCOUNT_WINDOW_SECONDS,
        message="Too many verification attempts for this email. Please wait before trying again.",
    )

    user = db.execute(
        select(User).where(User.email == normalized_email).with_for_update()
    ).scalar_one_or_none()

    if user is None:
        _record_audit_isolated(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="FAILURE",
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "unknown_email"},
        )
        raise APIException(
            message="Invalid or expired verification code.",
            status_code=400,
            error_code="INVALID_VERIFICATION_CODE",
        )

    if user.is_email_verified:
        _record_audit_isolated(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "already_verified"},
        )
        raise APIException(
            message="This email address is already verified. Please sign in.",
            status_code=400,
            error_code="ALREADY_VERIFIED",
        )

    code_record = (
        db.execute(
            select(EmailVerificationCode)
            .where(
                EmailVerificationCode.user_id == user.id,
                EmailVerificationCode.purpose == EMAIL_VERIFICATION_PURPOSE,
                EmailVerificationCode.consumed_at.is_(None),
                EmailVerificationCode.invalidated_at.is_(None),
            )
            .order_by(EmailVerificationCode.created_at.desc())
            .with_for_update()
        )
        .scalars()
        .first()
    )

    if code_record is None:
        _record_audit_isolated(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "no_active_code"},
        )
        raise APIException(
            message="No active verification code found. Please request a new code.",
            status_code=400,
            error_code="OTP_NOT_FOUND",
        )

    now = utcnow()
    if code_record.attempts >= code_record.max_attempts:
        _record_audit_isolated(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "max_attempts_exceeded"},
        )
        raise APIException(
            message=(
                "Maximum verification attempts exceeded. Please request a new verification code."
            ),
            status_code=429,
            error_code="OTP_MAX_ATTEMPTS_EXCEEDED",
            extra={"attempts_remaining": 0},
        )

    if ensure_utc(code_record.expires_at) <= now:
        _record_audit_isolated(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "otp_expired"},
        )
        raise APIException(
            message="Verification code has expired. Please request a new verification code.",
            status_code=400,
            error_code="OTP_EXPIRED",
        )

    is_valid_code = verify_otp_hash(
        payload.code,
        code_record.code_salt,
        user.id,
        EMAIL_VERIFICATION_PURPOSE,
        code_record.code_hash,
    )
    if not is_valid_code:
        code_record.attempts += 1
        remaining = max(0, code_record.max_attempts - code_record.attempts)
        record_auth_audit_event(
            db,
            event_type="EMAIL_VERIFICATION_FAILED",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "reason": "invalid_code",
                "attempts": code_record.attempts,
                "max_attempts": code_record.max_attempts,
            },
        )
        db.commit()

        if remaining == 0:
            raise APIException(
                message=(
                    "Invalid verification code. Maximum attempts reached; "
                    "please request a new code."
                ),
                status_code=400,
                error_code="OTP_MAX_ATTEMPTS_EXCEEDED",
                extra={"attempts_remaining": 0},
            )
        raise APIException(
            message=f"Invalid verification code. {remaining} attempt(s) remaining.",
            status_code=400,
            error_code="INVALID_VERIFICATION_CODE",
            extra={"attempts_remaining": remaining},
        )

    # Atomic conditional state transition: prevents concurrent verification races
    # even on engines without row-level SELECT FOR UPDATE locking.
    consumed_res = db.execute(
        update(EmailVerificationCode)
        .where(
            EmailVerificationCode.id == code_record.id,
            EmailVerificationCode.consumed_at.is_(None),
            EmailVerificationCode.invalidated_at.is_(None),
        )
        .values(consumed_at=now)
    )
    if consumed_res.rowcount != 1:
        db.rollback()
        raise APIException(
            message="This verification code has already been used.",
            status_code=400,
            error_code="OTP_ALREADY_USED",
        )

    user_res = db.execute(
        update(User)
        .where(User.id == user.id, User.is_email_verified.is_(False))
        .values(
            is_email_verified=True,
            email_verified_at=now,
            updated_at=now,
            account_status=case(
                (
                    User.account_status == AccountStatus.PENDING_VERIFICATION.value,
                    AccountStatus.ACTIVE.value,
                ),
                else_=User.account_status,
            ),
        )
    )
    if user_res.rowcount != 1:
        db.rollback()
        raise APIException(
            message="This email address is already verified. Please sign in.",
            status_code=400,
            error_code="ALREADY_VERIFIED",
        )

    db.execute(
        update(EmailVerificationCode)
        .where(
            EmailVerificationCode.user_id == user.id,
            EmailVerificationCode.purpose == EMAIL_VERIFICATION_PURPOSE,
            EmailVerificationCode.id != code_record.id,
            EmailVerificationCode.consumed_at.is_(None),
            EmailVerificationCode.invalidated_at.is_(None),
        )
        .values(invalidated_at=now)
    )
    record_auth_audit_event(
        db,
        event_type="EMAIL_VERIFICATION_SUCCESS",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()

    return VerifyEmailResponse(
        message="Email verified successfully. Please sign in to continue.",
        verified=True,
        redirect_to="/login",
    )


def resend_verification_otp(
    db: Session,
    payload: ResendVerificationRequest,
    *,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> ResendVerificationResponse:
    normalized_email = normalize_email(str(payload.email))
    ip_key = hash_identifier(ip_address or "unknown")
    email_key = hash_identifier(normalized_email)

    RateLimitService.enforce(
        db,
        bucket_key=f"resend:ip:{ip_key}",
        limit=settings.RATE_LIMIT_RESEND_IP_MAX,
        window_seconds=settings.RATE_LIMIT_RESEND_IP_WINDOW_SECONDS,
        message="Too many verification email requests from your network. Please try again later.",
    )
    RateLimitService.enforce(
        db,
        bucket_key=f"resend:account:{email_key}",
        limit=settings.RATE_LIMIT_RESEND_ACCOUNT_MAX,
        window_seconds=settings.RATE_LIMIT_RESEND_ACCOUNT_WINDOW_SECONDS,
        message="Too many verification code requests. Please try again later.",
    )
    RateLimitService.check_blocked(
        db,
        bucket_key=f"resend:cooldown:{email_key}",
        limit=1,
        message=(
            f"Please wait {settings.OTP_RESEND_COOLDOWN_SECONDS} seconds "
            "before requesting a new code."
        ),
        error_code="RESEND_COOLDOWN_ACTIVE",
    )

    user = db.execute(
        select(User).where(User.email == normalized_email).with_for_update()
    ).scalar_one_or_none()

    generic_response = ResendVerificationResponse(
        message=(
            "If an unverified account exists for this email, a new verification code has been sent."
        ),
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )

    if user is None or user.is_email_verified:
        # Release any row lock before recording cooldown & audit event.
        reason = "already_verified" if (user and user.is_email_verified) else "unknown_email"
        user_id = user.id if user else None
        _record_audit_isolated(
            db,
            event_type="OTP_RESEND_IGNORED",
            outcome="DENIED" if (user and user.is_email_verified) else "FAILURE",
            user_id=user_id,
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": reason},
        )
        # Apply the same cooldown bucket to unknown/verified emails to prevent enumeration.
        RateLimitService.record_hit(
            db,
            bucket_key=f"resend:cooldown:{email_key}",
            window_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
        )
        return generic_response

    now = utcnow()
    latest_code = (
        db.execute(
            select(EmailVerificationCode)
            .where(
                EmailVerificationCode.user_id == user.id,
                EmailVerificationCode.purpose == EMAIL_VERIFICATION_PURPOSE,
            )
            .order_by(EmailVerificationCode.created_at.desc())
            .with_for_update()
        )
        .scalars()
        .first()
    )
    if latest_code is not None:
        elapsed = (now - ensure_utc(latest_code.created_at)).total_seconds()
        if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            retry_after = max(1, math.ceil(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed))
            raise APIException(
                message=(
                    f"Please wait {retry_after} second(s) before requesting "
                    "a new verification code."
                ),
                status_code=429,
                error_code="RESEND_COOLDOWN_ACTIVE",
                headers={"Retry-After": str(retry_after)},
                extra={"retry_after": retry_after},
            )

    email_service.validate_configuration()

    try:
        # Invalidate any previously active codes before issuing the replacement OTP.
        db.execute(
            update(EmailVerificationCode)
            .where(
                EmailVerificationCode.user_id == user.id,
                EmailVerificationCode.purpose == EMAIL_VERIFICATION_PURPOSE,
                EmailVerificationCode.consumed_at.is_(None),
                EmailVerificationCode.invalidated_at.is_(None),
            )
            .values(invalidated_at=now)
        )
        db.flush()

        otp_code = generate_numeric_otp(settings.OTP_LENGTH)
        otp_salt = generate_otp_salt()
        otp_hash = hash_otp(otp_code, otp_salt, user.id, EMAIL_VERIFICATION_PURPOSE)

        db.add(
            EmailVerificationCode(
                user_id=user.id,
                code_hash=otp_hash,
                code_salt=otp_salt,
                purpose=EMAIL_VERIFICATION_PURPOSE,
                expires_at=now + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
                attempts=0,
                max_attempts=settings.OTP_MAX_ATTEMPTS,
                requested_ip=ip_address[:64] if ip_address else None,
                created_at=now,
            )
        )
        db.flush()

        email_service.send_verification_otp(
            recipient_email=user.email,
            full_name=user.full_name,
            otp_code=otp_code,
            expires_minutes=settings.OTP_EXPIRY_MINUTES,
        )

        record_auth_audit_event(
            db,
            event_type="OTP_RESENT",
            outcome="SUCCESS",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
    except (EmailConfigurationError, EmailDeliveryError):
        # Preserve prior verification code & cooldown on failure so user can safely retry.
        db.rollback()
        _record_audit_isolated(
            db,
            event_type="OTP_SEND_FAILED",
            outcome="FAILURE",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "provider_delivery_failure"},
        )
        raise

    RateLimitService.record_hit(
        db,
        bucket_key=f"resend:cooldown:{email_key}",
        window_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )
    return generic_response


def _issue_auth_session(
    db: Session,
    *,
    user: User,
    remember_me: bool,
    now,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> tuple[str, str, int, str, int]:
    session_id = str(uuid4())
    token_family_id = str(uuid4())
    raw_refresh_token = generate_refresh_token()
    refresh_hash = hash_refresh_token(raw_refresh_token)
    refresh_days = (
        settings.REMEMBER_ME_REFRESH_TOKEN_EXPIRE_DAYS
        if remember_me
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    refresh_ttl = timedelta(days=refresh_days)
    refresh_expires_at = now + refresh_ttl

    db.add(
        AuthSession(
            id=session_id,
            user_id=user.id,
            token_family_id=token_family_id,
            refresh_token_hash=refresh_hash,
            remember_me=remember_me,
            expires_at=refresh_expires_at,
            ip_address=ip_address[:64] if ip_address else None,
            user_agent=user_agent[:512] if user_agent else None,
            created_at=now,
            last_used_at=now,
        )
    )

    roles = user.role_names
    access_token, access_expires_in = create_access_token(user.id, session_id, roles)
    return (
        session_id,
        access_token,
        access_expires_in,
        raw_refresh_token,
        int(refresh_ttl.total_seconds()),
    )


def login_user(
    db: Session,
    payload: LoginRequest,
    *,
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> tuple[AuthResponse, str, int]:
    normalized_email = normalize_email(str(payload.email))
    ip_key = hash_identifier(ip_address or "unknown")
    email_key = hash_identifier(normalized_email)
    pair_fail_bucket = f"login:fail_pair:{email_key}:{ip_key}"
    acct_fail_bucket = f"login:fail_acct:{email_key}"

    RateLimitService.enforce(
        db,
        bucket_key=f"login:ip:{ip_key}",
        limit=settings.RATE_LIMIT_LOGIN_IP_MAX,
        window_seconds=settings.RATE_LIMIT_LOGIN_IP_WINDOW_SECONDS,
        message="Too many login attempts from your network. Please try again later.",
    )
    RateLimitService.check_blocked(
        db,
        bucket_key=pair_fail_bucket,
        limit=settings.RATE_LIMIT_LOGIN_ACCOUNT_MAX,
        message="Too many failed login attempts. Please wait before trying again.",
        error_code="LOGIN_RATE_LIMITED",
    )
    RateLimitService.check_blocked(
        db,
        bucket_key=acct_fail_bucket,
        limit=settings.RATE_LIMIT_LOGIN_ACCOUNT_MAX * 2,
        message="Too many failed login attempts for this account. Please wait before trying again.",
        error_code="LOGIN_RATE_LIMITED",
    )

    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
    password_ok = verify_password(
        payload.password,
        user.password_hash if user is not None else _DUMMY_PASSWORD_HASH,
    )

    if user is None or not password_ok:
        RateLimitService.record_hit(
            db,
            bucket_key=pair_fail_bucket,
            window_seconds=settings.RATE_LIMIT_LOGIN_ACCOUNT_WINDOW_SECONDS,
        )
        RateLimitService.record_hit(
            db,
            bucket_key=acct_fail_bucket,
            window_seconds=settings.RATE_LIMIT_LOGIN_ACCOUNT_WINDOW_SECONDS,
        )
        _record_audit_isolated(
            db,
            event_type="LOGIN_FAILED",
            outcome="FAILURE",
            user_id=user.id if user else None,
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "invalid_credentials"},
        )
        raise APIException(
            message="Invalid email or password.",
            status_code=401,
            error_code="INVALID_CREDENTIALS",
        )

    # Check account status and email verification independently.
    if user.account_status == AccountStatus.SUSPENDED.value:
        _record_audit_isolated(
            db,
            event_type="LOGIN_DENIED_STATUS",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"account_status": user.account_status},
        )
        raise APIException(
            message="Your account has been suspended. Please contact CouponMart support.",
            status_code=403,
            error_code="ACCOUNT_SUSPENDED",
        )

    if user.account_status == AccountStatus.DISABLED.value:
        _record_audit_isolated(
            db,
            event_type="LOGIN_DENIED_STATUS",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"account_status": user.account_status},
        )
        raise APIException(
            message="This account has been disabled.",
            status_code=403,
            error_code="ACCOUNT_DISABLED",
        )

    if (
        not user.is_email_verified
        or user.account_status == AccountStatus.PENDING_VERIFICATION.value
    ):
        _record_audit_isolated(
            db,
            event_type="LOGIN_DENIED_UNVERIFIED",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "account_status": user.account_status,
                "is_email_verified": user.is_email_verified,
            },
        )
        raise APIException(
            message="Please verify your email address before signing in.",
            status_code=403,
            error_code="EMAIL_NOT_VERIFIED",
            extra={
                "requires_verification": True,
                "email_masked": mask_email(user.email),
            },
        )

    if user.account_status != AccountStatus.ACTIVE.value:
        _record_audit_isolated(
            db,
            event_type="LOGIN_DENIED_STATUS",
            outcome="DENIED",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"account_status": user.account_status},
        )
        raise APIException(
            message="Account access is currently restricted.",
            status_code=403,
            error_code="ACCOUNT_INACTIVE",
        )

    now = utcnow()
    if needs_password_rehash(user.password_hash):
        user.password_hash = get_password_hash(payload.password)

    user.last_login_at = now
    user.updated_at = now

    (
        session_id,
        access_token,
        access_expires_in,
        raw_refresh_token,
        refresh_max_age,
    ) = _issue_auth_session(
        db,
        user=user,
        remember_me=payload.remember_me,
        now=now,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    record_auth_audit_event(
        db,
        event_type="LOGIN_SUCCESS",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"session_id": session_id, "remember_me": payload.remember_me},
    )
    db.commit()
    db.refresh(user)

    RateLimitService.reset(db, bucket_key=pair_fail_bucket)

    return (
        AuthResponse(
            message="Signed in successfully.",
            access_token=access_token,
            token_type="bearer",
            expires_in=access_expires_in,
            user=serialize_user(user),
        ),
        raw_refresh_token,
        refresh_max_age,
    )


def refresh_session(
    db: Session,
    *,
    raw_refresh_token: Optional[str],
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> tuple[AuthResponse, str, int]:
    ip_key = hash_identifier(ip_address or "unknown")
    RateLimitService.enforce(
        db,
        bucket_key=f"refresh:ip:{ip_key}",
        limit=settings.RATE_LIMIT_REFRESH_IP_MAX,
        window_seconds=settings.RATE_LIMIT_REFRESH_IP_WINDOW_SECONDS,
        message="Too many session refresh requests.",
    )

    if not raw_refresh_token:
        raise APIException(
            message="Authentication session not found. Please sign in.",
            status_code=401,
            error_code="MISSING_REFRESH_TOKEN",
        )

    token_hash = hash_refresh_token(raw_refresh_token)
    session = db.execute(
        select(AuthSession).where(AuthSession.refresh_token_hash == token_hash).with_for_update()
    ).scalar_one_or_none()

    if session is None:
        raise APIException(
            message="Invalid authentication session. Please sign in again.",
            status_code=401,
            error_code="INVALID_SESSION",
        )

    now = utcnow()
    if session.revoked_at is not None:
        # Refresh token reuse detected: revoke the entire token family immediately.
        db.execute(
            update(AuthSession)
            .where(
                AuthSession.token_family_id == session.token_family_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now, revoked_reason="TOKEN_REUSE_DETECTED")
        )
        record_auth_audit_event(
            db,
            event_type="TOKEN_REUSE_DETECTED",
            outcome="DENIED",
            user_id=session.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"token_family_id": session.token_family_id},
        )
        db.commit()
        raise APIException(
            message="Session was revoked due to security policy. Please sign in again.",
            status_code=401,
            error_code="SESSION_REVOKED",
        )

    if ensure_utc(session.expires_at) <= now:
        session.revoked_at = now
        session.revoked_reason = "EXPIRED"
        record_auth_audit_event(
            db,
            event_type="SESSION_EXPIRED",
            outcome="FAILURE",
            user_id=session.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
        raise APIException(
            message="Your session has expired. Please sign in again.",
            status_code=401,
            error_code="SESSION_EXPIRED",
        )

    user = db.execute(select(User).where(User.id == session.user_id)).scalar_one_or_none()
    if (
        user is None
        or not user.is_email_verified
        or user.account_status != AccountStatus.ACTIVE.value
    ):
        session.revoked_at = now
        session.revoked_reason = "ACCOUNT_INACTIVE"
        record_auth_audit_event(
            db,
            event_type="LOGIN_DENIED_STATUS",
            outcome="DENIED",
            user_id=session.user_id,
            email=user.email if user else None,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "refresh_rejected_account_inactive"},
        )
        db.commit()
        raise APIException(
            message="Account is not active or email is unverified.",
            status_code=403,
            error_code="ACCOUNT_INACTIVE",
        )

    new_session_id = str(uuid4())
    new_raw_refresh_token = generate_refresh_token()
    new_refresh_hash = hash_refresh_token(new_raw_refresh_token)
    refresh_days = (
        settings.REMEMBER_ME_REFRESH_TOKEN_EXPIRE_DAYS
        if session.remember_me
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    refresh_ttl = timedelta(days=refresh_days)
    new_expires_at = now + refresh_ttl

    session.revoked_at = now
    session.revoked_reason = "ROTATED"
    session.replaced_by_session_id = new_session_id
    session.last_used_at = now

    db.add(
        AuthSession(
            id=new_session_id,
            user_id=user.id,
            token_family_id=session.token_family_id,
            refresh_token_hash=new_refresh_hash,
            remember_me=session.remember_me,
            expires_at=new_expires_at,
            ip_address=ip_address[:64] if ip_address else None,
            user_agent=user_agent[:512] if user_agent else None,
            created_at=now,
            last_used_at=now,
        )
    )

    roles = user.role_names
    access_token, access_expires_in = create_access_token(user.id, new_session_id, roles)

    record_auth_audit_event(
        db,
        event_type="TOKEN_REFRESHED",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"session_id": new_session_id},
    )
    db.commit()

    return (
        AuthResponse(
            message="Session refreshed.",
            access_token=access_token,
            token_type="bearer",
            expires_in=access_expires_in,
            user=serialize_user(user),
        ),
        new_raw_refresh_token,
        int(refresh_ttl.total_seconds()),
    )


def logout_session(
    db: Session,
    *,
    raw_refresh_token: Optional[str],
    access_session_id: Optional[str],
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> None:
    session: Optional[AuthSession] = None

    if raw_refresh_token:
        token_hash = hash_refresh_token(raw_refresh_token)
        session = db.execute(
            select(AuthSession)
            .where(AuthSession.refresh_token_hash == token_hash)
            .with_for_update()
        ).scalar_one_or_none()

    if session is None and access_session_id:
        session = db.execute(
            select(AuthSession).where(AuthSession.id == access_session_id).with_for_update()
        ).scalar_one_or_none()

    if session is not None and session.revoked_at is None:
        now = utcnow()
        session.revoked_at = now
        session.revoked_reason = "USER_LOGOUT"
        record_auth_audit_event(
            db,
            event_type="LOGOUT",
            outcome="SUCCESS",
            user_id=session.user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"session_id": session.id},
        )
        db.commit()


def authenticate_or_provision_google_user(
    db: Session,
    *,
    google_sub: str,
    email: str,
    full_name: Optional[str],
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> tuple[User, str, int]:
    """Authenticate an existing account or provision a verified BUYER via Google OIDC."""
    normalized_email = normalize_email(email)
    now = utcnow()

    user_by_sub = db.execute(
        select(User).where(User.google_sub == google_sub).with_for_update()
    ).scalar_one_or_none()
    user_by_email = db.execute(
        select(User).where(User.email == normalized_email).with_for_update()
    ).scalar_one_or_none()

    if user_by_sub is not None and user_by_email is not None and user_by_sub.id != user_by_email.id:
        _record_audit_isolated(
            db,
            event_type="GOOGLE_LOGIN_FAILED",
            outcome="FAILURE",
            email=normalized_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "google_sub_email_conflict"},
        )
        raise APIException(
            message="Google account conflicts with another registered user account.",
            status_code=409,
            error_code="GOOGLE_ACCOUNT_CONFLICT",
        )

    user = user_by_sub or user_by_email
    linked_existing = False
    is_new_user = False

    if user is not None:
        if user.google_sub and user.google_sub != google_sub:
            _record_audit_isolated(
                db,
                event_type="GOOGLE_LOGIN_FAILED",
                outcome="DENIED",
                user_id=user.id,
                email=user.email,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"reason": "different_google_sub_already_linked"},
            )
            raise APIException(
                message="This email is already linked to a different Google account.",
                status_code=409,
                error_code="GOOGLE_ACCOUNT_CONFLICT",
            )

        if user.account_status == AccountStatus.SUSPENDED.value:
            _record_audit_isolated(
                db,
                event_type="LOGIN_DENIED_STATUS",
                outcome="DENIED",
                user_id=user.id,
                email=user.email,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"account_status": user.account_status, "provider": "google"},
            )
            raise APIException(
                message="Your account has been suspended. Please contact CouponMart support.",
                status_code=403,
                error_code="ACCOUNT_SUSPENDED",
            )

        if user.account_status == AccountStatus.DISABLED.value:
            _record_audit_isolated(
                db,
                event_type="LOGIN_DENIED_STATUS",
                outcome="DENIED",
                user_id=user.id,
                email=user.email,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"account_status": user.account_status, "provider": "google"},
            )
            raise APIException(
                message="This account has been disabled.",
                status_code=403,
                error_code="ACCOUNT_DISABLED",
            )

        if user.account_status not in (
            AccountStatus.ACTIVE.value,
            AccountStatus.PENDING_VERIFICATION.value,
        ):
            _record_audit_isolated(
                db,
                event_type="LOGIN_DENIED_STATUS",
                outcome="DENIED",
                user_id=user.id,
                email=user.email,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"account_status": user.account_status, "provider": "google"},
            )
            raise APIException(
                message="Account access is currently restricted.",
                status_code=403,
                error_code="ACCOUNT_INACTIVE",
            )

        if user.google_sub is None:
            user.google_sub = google_sub
            linked_existing = True

        # Preserve existing password_hash; verify pending accounts via verified Google email.
        if (
            not user.is_email_verified
            or user.account_status == AccountStatus.PENDING_VERIFICATION.value
        ):
            user.is_email_verified = True
            user.email_verified_at = user.email_verified_at or now
            user.account_status = AccountStatus.ACTIVE.value
            db.execute(
                update(EmailVerificationCode)
                .where(
                    EmailVerificationCode.user_id == user.id,
                    EmailVerificationCode.purpose == EMAIL_VERIFICATION_PURPOSE,
                    EmailVerificationCode.consumed_at.is_(None),
                    EmailVerificationCode.invalidated_at.is_(None),
                )
                .values(invalidated_at=now)
            )

        roles_by_name = ensure_roles_seeded(db)
        if not user.user_roles:
            db.add(
                UserRole(
                    user_id=user.id,
                    role_id=roles_by_name[RoleName.BUYER.value].id,
                    assigned_by=None,
                    assignment_reason="Default BUYER role assigned during Google sign-in",
                )
            )
            db.flush()
    else:
        is_new_user = True
        cleaned_name = " ".join((full_name or "").strip().split())
        if len(cleaned_name) < 2:
            local_part = normalized_email.split("@", 1)[0].replace(".", " ").strip()
            cleaned_name = local_part if len(local_part) >= 2 else "CouponMart User"
        cleaned_name = cleaned_name[:150]

        roles_by_name = ensure_roles_seeded(db)
        buyer_role = roles_by_name[RoleName.BUYER.value]
        user = User(
            full_name=cleaned_name,
            email=normalized_email,
            google_sub=google_sub,
            password_hash="!",
            is_email_verified=True,
            email_verified_at=now,
            account_status=AccountStatus.ACTIVE.value,
            created_at=now,
            updated_at=now,
            last_login_at=now,
        )
        db.add(user)
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise APIException(
                message="Unable to complete Google sign-in due to concurrent account creation.",
                status_code=409,
                error_code="GOOGLE_ACCOUNT_CONFLICT",
            ) from exc

        db.add(
            UserRole(
                user_id=user.id,
                role_id=buyer_role.id,
                assigned_by=None,
                assignment_reason="Default BUYER role assigned on Google OAuth sign-up",
            )
        )
        db.flush()
        db.refresh(user)

    user.last_login_at = now
    user.updated_at = now

    session_id, _, _, raw_refresh_token, refresh_max_age = _issue_auth_session(
        db,
        user=user,
        remember_me=False,
        now=now,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    if is_new_user:
        record_auth_audit_event(
            db,
            event_type="USER_REGISTERED",
            outcome="SUCCESS",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"provider": "google", "assigned_role": RoleName.BUYER.value},
        )
    elif linked_existing:
        record_auth_audit_event(
            db,
            event_type="GOOGLE_ACCOUNT_LINKED",
            outcome="SUCCESS",
            user_id=user.id,
            email=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"session_id": session_id},
        )

    record_auth_audit_event(
        db,
        event_type="GOOGLE_LOGIN_SUCCESS",
        outcome="SUCCESS",
        user_id=user.id,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"session_id": session_id},
    )
    db.commit()
    db.refresh(user)
    return user, raw_refresh_token, refresh_max_age


def update_user_profile(
    db: Session,
    *,
    user: User,
    payload: ProfileUpdateRequest,
) -> UserOut:
    user.full_name = payload.full_name
    user.updated_at = utcnow()
    db.commit()
    db.refresh(user)
    return serialize_user(user)
