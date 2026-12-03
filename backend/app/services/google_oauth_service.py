import hmac
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Mapping, Optional
from urllib.parse import urlencode
from uuid import uuid4

import httpx
from authlib.common.errors import AuthlibBaseError
from authlib.integrations.starlette_client import OAuth
from joserfc import jwt as jose_jwt
from joserfc.errors import JoseError
from joserfc.jwk import OctKey
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import APIException
from app.core.logging import logger
from app.core.security import hash_identifier
from app.services import auth_service
from app.services.audit_service import record_auth_audit_event
from app.services.rate_limit_service import RateLimitService
from app.utils.datetime_utils import utcnow

GOOGLE_SCOPES = "openid email profile"
ALLOWED_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
_OAUTH_STATE_AUDIENCE = "couponmart-google-oauth"

ALLOWED_OAUTH_ERROR_CODES = frozenset(
    {
        "google_not_configured",
        "discovery_unavailable",
        "invalid_state",
        "access_denied",
        "oauth_failed",
        "missing_code",
        "token_exchange_failed",
        "invalid_token",
        "unverified_email",
        "account_restricted",
        "account_conflict",
    }
)


@dataclass(frozen=True)
class GoogleCallbackOutcome:
    redirect_url: str
    refresh_token: Optional[str] = None
    refresh_max_age: Optional[int] = None


def sanitize_auth_source(source: Optional[str]) -> str:
    return "register" if source == "register" else "login"


def sanitize_frontend_next_path(candidate: Optional[str], default: str = "/dashboard") -> str:
    if not candidate:
        return default
    cleaned = candidate.strip()
    if any(ch in cleaned for ch in ("\r", "\n", "\x00", "\\")):
        return default
    if not cleaned.startswith("/") or cleaned.startswith("//"):
        return default
    if cleaned.startswith(("/login", "/register", "/verify-email")):
        return default
    return cleaned


def build_frontend_error_redirect(
    source: str,
    error_code: str,
    next_path: Optional[str] = None,
) -> str:
    safe_source = sanitize_auth_source(source)
    safe_code = error_code if error_code in ALLOWED_OAUTH_ERROR_CODES else "oauth_failed"
    query: dict[str, str] = {"oauth_error": safe_code}
    safe_next = sanitize_frontend_next_path(next_path, default="")
    if safe_next:
        query["next"] = safe_next
    base = settings.FRONTEND_URL.rstrip("/")
    return f"{base}/{safe_source}?{urlencode(query)}"


def build_frontend_success_redirect(next_path: Optional[str], default_route: str) -> str:
    safe_default = sanitize_frontend_next_path(default_route, default="/dashboard")
    target = sanitize_frontend_next_path(next_path, default=safe_default)
    return f"{settings.FRONTEND_URL.rstrip('/')}{target}"


def create_google_oauth_client() -> Any:
    oauth = OAuth()
    oauth.register(
        name="google",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        server_metadata_url=settings.GOOGLE_DISCOVERY_URL,
        client_kwargs={
            "scope": GOOGLE_SCOPES,
            "code_challenge_method": "S256",
        },
    )
    return oauth.create_client("google")


def _seal_oauth_state_token(
    *,
    state: str,
    nonce: str,
    code_verifier: str,
    source: str,
    next_path: str,
) -> str:
    secret = settings.effective_auth_secret
    if not secret or len(secret) < 32:
        raise APIException(
            message="Authentication signing secret is not configured.",
            status_code=503,
            error_code="AUTH_NOT_CONFIGURED",
        )
    now = utcnow()
    expires_at = now + timedelta(seconds=settings.GOOGLE_OAUTH_STATE_TTL_SECONDS)
    key = OctKey.import_key(secret)
    header = {"alg": settings.JWT_ALGORITHM, "typ": "JWT"}
    claims = {
        "state": state,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "source": source,
        "next_path": next_path,
        "iss": settings.JWT_ISSUER,
        "aud": _OAUTH_STATE_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": str(uuid4()),
    }
    return jose_jwt.encode(header, claims, key)


def _unseal_oauth_state_token(raw_token: Optional[str]) -> Optional[dict[str, str]]:
    secret = settings.effective_auth_secret
    if not raw_token or not secret or len(secret) < 32 or len(raw_token) > 4096:
        return None
    key = OctKey.import_key(secret)
    try:
        decoded = jose_jwt.decode(raw_token, key, algorithms=[settings.JWT_ALGORITHM])
        registry = jose_jwt.JWTClaimsRegistry(
            iss={"essential": True, "value": settings.JWT_ISSUER},
            aud={"essential": True, "value": _OAUTH_STATE_AUDIENCE},
            exp={"essential": True},
        )
        registry.validate(decoded.claims)
    except JoseError:
        return None

    claims = dict(decoded.claims)
    state = str(claims.get("state") or "")
    nonce = str(claims.get("nonce") or "")
    code_verifier = str(claims.get("code_verifier") or "")
    if not state or not nonce or not code_verifier:
        return None
    return {
        "state": state,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "source": sanitize_auth_source(str(claims.get("source") or "")),
        "next_path": sanitize_frontend_next_path(str(claims.get("next_path") or ""), default=""),
    }


def _validate_google_id_token_claims(
    userinfo: Mapping[str, Any],
    *,
    expected_client_id: str,
    expected_nonce: str,
) -> tuple[str, str, Optional[str], Optional[str]]:
    iss = str(userinfo.get("iss") or "")
    if iss not in ALLOWED_ISSUERS:
        return "", "", None, "invalid_token"

    aud = userinfo.get("aud")
    if isinstance(aud, str):
        aud_valid = hmac.compare_digest(aud, expected_client_id)
    elif isinstance(aud, list):
        aud_valid = any(
            isinstance(item, str) and hmac.compare_digest(item, expected_client_id) for item in aud
        )
        if aud_valid and len(aud) > 1:
            azp = str(userinfo.get("azp") or "")
            aud_valid = bool(azp and hmac.compare_digest(azp, expected_client_id))
    else:
        aud_valid = False
    if not aud_valid:
        return "", "", None, "invalid_token"

    token_nonce = str(userinfo.get("nonce") or "")
    if not token_nonce or not hmac.compare_digest(token_nonce, expected_nonce):
        return "", "", None, "invalid_token"

    exp = userinfo.get("exp")
    if not isinstance(exp, (int, float)) or float(exp) <= utcnow().timestamp() - 60:
        return "", "", None, "invalid_token"

    sub = str(userinfo.get("sub") or "").strip()
    raw_email = userinfo.get("email")
    if not sub or not isinstance(raw_email, str) or "@" not in raw_email:
        return "", "", None, "invalid_token"

    if userinfo.get("email_verified") is not True:
        return sub, raw_email, None, "unverified_email"

    full_name = str(userinfo.get("name") or "").strip() or None
    return sub, raw_email, full_name, None


async def start_google_authorization(
    db: Session,
    *,
    source: Optional[str],
    next_path: Optional[str],
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> tuple[str, Optional[str]]:
    ip_key = hash_identifier(ip_address or "unknown")
    RateLimitService.enforce(
        db,
        bucket_key=f"google_oauth:ip:{ip_key}",
        limit=settings.RATE_LIMIT_LOGIN_IP_MAX,
        window_seconds=settings.RATE_LIMIT_LOGIN_IP_WINDOW_SECONDS,
        message="Too many sign-in attempts from your network. Please try again later.",
    )

    auth_source = sanitize_auth_source(source)
    safe_next = sanitize_frontend_next_path(next_path, default="")

    if not settings.is_google_oauth_configured() or not settings.is_auth_secret_valid():
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_START_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "google_not_configured"},
            commit=True,
        )
        return build_frontend_error_redirect(
            auth_source, "google_not_configured", safe_next or None
        ), None

    google_client = create_google_oauth_client()
    try:
        auth_data = await google_client.create_authorization_url(
            settings.effective_google_redirect_uri,
            prompt="select_account",
        )
    except (AuthlibBaseError, httpx.HTTPError, RuntimeError, ValueError) as exc:
        logger.warning("Google OAuth discovery failed: %s", type(exc).__name__)
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_START_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "discovery_unavailable"},
            commit=True,
        )
        return build_frontend_error_redirect(
            auth_source, "discovery_unavailable", safe_next or None
        ), None

    state = str(auth_data.get("state") or "")
    nonce = str(auth_data.get("nonce") or "")
    code_verifier = str(auth_data.get("code_verifier") or "")
    auth_url = str(auth_data.get("url") or "")
    if not state or not nonce or not code_verifier or not auth_url:
        return build_frontend_error_redirect(
            auth_source, "discovery_unavailable", safe_next or None
        ), None

    sealed_state = _seal_oauth_state_token(
        state=state,
        nonce=nonce,
        code_verifier=code_verifier,
        source=auth_source,
        next_path=safe_next,
    )
    record_auth_audit_event(
        db,
        event_type="GOOGLE_OAUTH_STARTED",
        outcome="SUCCESS",
        ip_address=ip_address,
        user_agent=user_agent,
        details={"source": auth_source},
        commit=True,
    )
    return auth_url, sealed_state


async def handle_google_callback(
    db: Session,
    *,
    query_params: Mapping[str, str],
    raw_state_cookie: Optional[str],
    ip_address: Optional[str],
    user_agent: Optional[str],
) -> GoogleCallbackOutcome:
    state_claims = _unseal_oauth_state_token(raw_state_cookie)
    auth_source = state_claims["source"] if state_claims else "login"
    safe_next = state_claims["next_path"] if state_claims else None

    query_state = str(query_params.get("state") or "")
    if (
        state_claims is None
        or not query_state
        or not hmac.compare_digest(state_claims["state"], query_state)
    ):
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "invalid_state"},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, "invalid_state", safe_next)
        )

    provider_error = query_params.get("error")
    if provider_error:
        mapped_error = "access_denied" if provider_error == "access_denied" else "oauth_failed"
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "provider_error", "provider_error": str(provider_error)[:64]},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, mapped_error, safe_next)
        )

    if not settings.is_google_oauth_configured():
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(
                auth_source, "google_not_configured", safe_next
            )
        )

    code = str(query_params.get("code") or "").strip()
    if not code:
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "missing_code"},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, "missing_code", safe_next)
        )

    google_client = create_google_oauth_client()
    try:
        token = await google_client.fetch_access_token(
            redirect_uri=settings.effective_google_redirect_uri,
            code=code,
            code_verifier=state_claims["code_verifier"],
        )
    except (AuthlibBaseError, httpx.HTTPError, RuntimeError, ValueError) as exc:
        logger.warning("Google token exchange failed: %s", type(exc).__name__)
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "token_exchange_failed"},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(
                auth_source, "token_exchange_failed", safe_next
            )
        )

    if not isinstance(token, dict) or not token.get("id_token"):
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "missing_id_token"},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, "invalid_token", safe_next)
        )

    expected_client_id = str(settings.GOOGLE_CLIENT_ID)
    claims_options = {
        "iss": {"values": list(ALLOWED_ISSUERS)},
        "aud": {"values": [expected_client_id]},
    }
    try:
        userinfo = await google_client.parse_id_token(
            token,
            nonce=state_claims["nonce"],
            claims_options=claims_options,
            leeway=60,
        )
    except (
        AuthlibBaseError,
        JoseError,
        httpx.HTTPError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
        logger.warning("Google ID token validation failed: %s", type(exc).__name__)
        record_auth_audit_event(
            db,
            event_type="GOOGLE_OAUTH_FAILED",
            outcome="FAILURE",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "invalid_id_token"},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, "invalid_token", safe_next)
        )

    if userinfo is None:
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, "invalid_token", safe_next)
        )

    google_sub, verified_email, full_name, claim_error = _validate_google_id_token_claims(
        userinfo,
        expected_client_id=expected_client_id,
        expected_nonce=state_claims["nonce"],
    )
    if claim_error is not None:
        record_auth_audit_event(
            db,
            event_type=(
                "GOOGLE_LOGIN_DENIED_UNVERIFIED"
                if claim_error == "unverified_email"
                else "GOOGLE_OAUTH_FAILED"
            ),
            outcome="DENIED" if claim_error == "unverified_email" else "FAILURE",
            email=verified_email or None,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": claim_error},
            commit=True,
        )
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, claim_error, safe_next)
        )

    try:
        user, raw_refresh_token, refresh_max_age = (
            auth_service.authenticate_or_provision_google_user(
                db,
                google_sub=google_sub,
                email=verified_email,
                full_name=full_name,
                ip_address=ip_address,
                user_agent=user_agent,
            )
        )
    except APIException as exc:
        error_map = {
            "ACCOUNT_SUSPENDED": "account_restricted",
            "ACCOUNT_DISABLED": "account_restricted",
            "ACCOUNT_INACTIVE": "account_restricted",
            "GOOGLE_ACCOUNT_CONFLICT": "account_conflict",
        }
        mapped = error_map.get(exc.error_code or "", "oauth_failed")
        return GoogleCallbackOutcome(
            redirect_url=build_frontend_error_redirect(auth_source, mapped, safe_next)
        )

    user_out = auth_service.serialize_user(user)
    success_url = build_frontend_success_redirect(safe_next, user_out.dashboard_route)
    return GoogleCallbackOutcome(
        redirect_url=success_url,
        refresh_token=raw_refresh_token,
        refresh_max_age=refresh_max_age,
    )
