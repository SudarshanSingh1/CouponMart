from typing import Callable, Optional

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import APIException
from app.core.permissions import (
    AccountStatus,
    Permission,
    RoleName,
    resolve_permissions,
)
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.auth_session import AuthSession
from app.models.role import UserRole
from app.models.user import User
from app.services.audit_service import record_auth_audit_event
from app.utils.datetime_utils import ensure_utc, utcnow

_bearer_scheme = HTTPBearer(auto_error=False)


def validate_cookie_csrf(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin:
        allowed_origins = {o.rstrip("/") for o in settings.CORS_ORIGINS}
        if origin.rstrip("/") not in allowed_origins:
            raise APIException(
                message="Cross-origin request rejected.",
                status_code=403,
                error_code="CSRF_ORIGIN_MISMATCH",
            )

    sec_fetch_site = request.headers.get("sec-fetch-site")
    if sec_fetch_site == "cross-site" and settings.COOKIE_SAMESITE != "none":
        raise APIException(
            message="Cross-site cookie request rejected.",
            status_code=403,
            error_code="CSRF_FETCH_SITE_REJECTED",
        )


def get_client_ip(request: Request) -> Optional[str]:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return None


def get_user_agent(request: Request) -> Optional[str]:
    ua = request.headers.get("user-agent")
    return ua[:512] if ua else None


def get_optional_access_claims(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> Optional[dict]:
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer":
        raise APIException(
            message="Unsupported authentication scheme.",
            status_code=401,
            error_code="INVALID_AUTH_SCHEME",
        )
    return decode_access_token(credentials.credentials)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise APIException(
            message="Authentication is required.",
            status_code=401,
            error_code="NOT_AUTHENTICATED",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = decode_access_token(credentials.credentials)

    try:
        user_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise APIException(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        ) from exc

    session_id = str(claims.get("sid") or "")
    if not session_id:
        raise APIException(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        )

    auth_session = (
        db.execute(
            select(AuthSession)
            .options(
                joinedload(AuthSession.user).joinedload(User.user_roles).joinedload(UserRole.role)
            )
            .where(
                AuthSession.id == session_id,
                AuthSession.user_id == user_id,
            )
        )
        .unique()
        .scalar_one_or_none()
    )

    now = utcnow()
    if auth_session is None or auth_session.revoked_at is not None:
        raise APIException(
            message="Authentication session has been revoked. Please sign in again.",
            status_code=401,
            error_code="SESSION_REVOKED",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if ensure_utc(auth_session.expires_at) <= now:
        raise APIException(
            message="Authentication session has expired. Please sign in again.",
            status_code=401,
            error_code="SESSION_EXPIRED",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = auth_session.user
    if user is None:
        raise APIException(
            message="Authenticated user no longer exists.",
            status_code=401,
            error_code="USER_NOT_FOUND",
        )

    if not user.is_email_verified:
        raise APIException(
            message="Email verification is required.",
            status_code=403,
            error_code="EMAIL_NOT_VERIFIED",
        )

    if user.account_status != AccountStatus.ACTIVE.value:
        raise APIException(
            message="Your account is not active.",
            status_code=403,
            error_code="ACCOUNT_INACTIVE",
        )

    return user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if credentials is None:
        return None
    return get_current_user(credentials=credentials, db=db)


def require_roles(*allowed_roles: RoleName) -> Callable[..., User]:
    allowed_set = {role.value for role in allowed_roles}

    def dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        user_roles = set(current_user.role_names)
        if not (user_roles & allowed_set):
            record_auth_audit_event(
                db,
                event_type="AUTHORIZATION_DENIED",
                outcome="DENIED",
                user_id=current_user.id,
                email=current_user.email,
                ip_address=get_client_ip(request),
                user_agent=get_user_agent(request),
                details={
                    "path": request.url.path,
                    "required_roles": sorted(allowed_set),
                    "user_roles": sorted(user_roles),
                },
                commit=True,
            )
            raise APIException(
                message="You do not have permission to access this resource.",
                status_code=403,
                error_code="FORBIDDEN",
            )
        return current_user

    return dependency


def require_permissions(*required_permissions: Permission) -> Callable[..., User]:
    required_set = {perm.value for perm in required_permissions}

    def dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        user_perms = set(resolve_permissions(current_user.role_names))
        if not required_set.issubset(user_perms):
            record_auth_audit_event(
                db,
                event_type="AUTHORIZATION_DENIED",
                outcome="DENIED",
                user_id=current_user.id,
                email=current_user.email,
                ip_address=get_client_ip(request),
                user_agent=get_user_agent(request),
                details={
                    "path": request.url.path,
                    "required_permissions": sorted(required_set),
                },
                commit=True,
            )
            raise APIException(
                message="You do not have permission to perform this action.",
                status_code=403,
                error_code="FORBIDDEN",
            )
        return current_user

    return dependency
