from typing import Any, Optional

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.auth_audit_event import AuthAuditEvent

_FORBIDDEN_DETAIL_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "confirm_password",
        "otp",
        "code",
        "code_hash",
        "code_salt",
        "token",
        "access_token",
        "refresh_token",
        "refresh_token_hash",
        "secret",
        "api_key",
    }
)


def _sanitize_details(details: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    if not details:
        return None
    sanitized: dict[str, Any] = {}
    for key, value in details.items():
        if str(key).lower() in _FORBIDDEN_DETAIL_KEYS:
            continue
        sanitized[key] = value
    return sanitized or None


def record_auth_audit_event(
    db: Session,
    *,
    event_type: str,
    outcome: str,
    user_id: Optional[int] = None,
    email: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    commit: bool = False,
) -> AuthAuditEvent:
    safe_details = _sanitize_details(details)
    event = AuthAuditEvent(
        user_id=user_id,
        email=email.strip().lower() if email else None,
        event_type=event_type,
        outcome=outcome,
        ip_address=ip_address[:64] if ip_address else None,
        user_agent=user_agent[:512] if user_agent else None,
        details=safe_details,
    )
    db.add(event)
    if commit:
        db.commit()
    logger.info(
        "Audit event=%s outcome=%s user_id=%s ip=%s",
        event_type,
        outcome,
        user_id,
        ip_address or "unknown",
    )
    return event
