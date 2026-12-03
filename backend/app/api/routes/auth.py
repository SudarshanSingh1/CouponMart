from typing import Optional

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_client_ip,
    get_current_user,
    get_optional_access_claims,
    get_user_agent,
    validate_cookie_csrf,
)
from app.core.config import settings
from app.core.exceptions import APIException
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthProvidersResponse,
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResendVerificationResponse,
    UserOut,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.services import auth_service, google_oauth_service

router = APIRouter()


def _auth_cookie_path() -> str:
    return f"{settings.API_V1_STR}/auth"


def _google_oauth_cookie_path() -> str:
    return f"{settings.API_V1_STR}/auth/google"


def _set_google_state_cookie(response: Response, state_token: str) -> None:
    response.set_cookie(
        key=settings.GOOGLE_OAUTH_STATE_COOKIE_NAME,
        value=state_token,
        max_age=settings.GOOGLE_OAUTH_STATE_TTL_SECONDS,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite="lax",
        path=_google_oauth_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )


def _clear_google_state_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.GOOGLE_OAUTH_STATE_COOKIE_NAME,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite="lax",
        path=_google_oauth_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )


_SESSION_HINT_COOKIE_NAME = "cm_has_session"


def _set_refresh_cookie(response: Response, raw_refresh_token: str, max_age: int) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=raw_refresh_token,
        max_age=max_age,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path=_auth_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )
    response.set_cookie(
        key=_SESSION_HINT_COOKIE_NAME,
        value="1",
        max_age=max_age,
        httponly=False,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path="/",
        domain=settings.COOKIE_DOMAIN or None,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        httponly=True,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path=_auth_cookie_path(),
        domain=settings.COOKIE_DOMAIN or None,
    )
    response.delete_cookie(
        key=_SESSION_HINT_COOKIE_NAME,
        httponly=False,
        secure=bool(settings.COOKIE_SECURE),
        samesite=settings.COOKIE_SAMESITE,
        path="/",
        domain=settings.COOKIE_DOMAIN or None,
    )


def _validate_cookie_csrf(request: Request) -> None:
    validate_cookie_csrf(request)


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return auth_service.register_user(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/verify-email",
    response_model=VerifyEmailResponse,
    status_code=status.HTTP_200_OK,
)
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return auth_service.verify_email_otp(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/resend-verification",
    response_model=ResendVerificationResponse,
    status_code=status.HTTP_200_OK,
)
def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return auth_service.resend_verification_otp(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    auth_response, raw_refresh_token, refresh_max_age = auth_service.login_user(
        db,
        payload,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _set_refresh_cookie(response, raw_refresh_token, refresh_max_age)
    return auth_response


@router.post(
    "/refresh",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _validate_cookie_csrf(request)
    raw_refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    try:
        auth_response, new_raw_refresh_token, refresh_max_age = auth_service.refresh_session(
            db,
            raw_refresh_token=raw_refresh_token,
            ip_address=get_client_ip(request),
            user_agent=get_user_agent(request),
        )
    except APIException:
        _clear_refresh_cookie(response)
        raise

    _set_refresh_cookie(response, new_raw_refresh_token, refresh_max_age)
    return auth_response


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _validate_cookie_csrf(request)
    raw_refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)

    access_session_id: Optional[str] = None
    auth_header = request.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        try:
            from app.core.security import decode_access_token

            claims = decode_access_token(token)
            access_session_id = str(claims.get("sid") or "") or None
        except APIException:
            access_session_id = None

    auth_service.logout_session(
        db,
        raw_refresh_token=raw_refresh_token,
        access_session_id=access_session_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    _clear_refresh_cookie(response)
    response.headers["Clear-Site-Data"] = '"cookies", "storage", "cache"'
    return MessageResponse(message="Signed out successfully.")


@router.get(
    "/me",
    response_model=UserOut,
    status_code=status.HTTP_200_OK,
)
def read_auth_me(
    current_user: User = Depends(get_current_user),
    _: Optional[dict] = Depends(get_optional_access_claims),
):
    return auth_service.serialize_user(current_user)


@router.get(
    "/providers",
    response_model=AuthProvidersResponse,
    status_code=status.HTTP_200_OK,
)
def read_auth_providers():
    return AuthProvidersResponse(
        google_oauth_enabled=settings.is_google_oauth_configured(),
    )


@router.get("/google/login")
async def google_login(
    request: Request,
    source: Optional[str] = None,
    next: Optional[str] = None,
    db: Session = Depends(get_db),
):
    redirect_url, sealed_state = await google_oauth_service.start_google_authorization(
        db,
        source=source,
        next_path=next,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    response = RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)
    if sealed_state:
        _set_google_state_cookie(response, sealed_state)
    else:
        _clear_google_state_cookie(response)
    return response


@router.get("/google/callback")
async def google_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    outcome = await google_oauth_service.handle_google_callback(
        db,
        query_params=request.query_params,
        raw_state_cookie=request.cookies.get(settings.GOOGLE_OAUTH_STATE_COOKIE_NAME),
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    response = RedirectResponse(url=outcome.redirect_url, status_code=status.HTTP_302_FOUND)
    _clear_google_state_cookie(response)
    if outcome.refresh_token and outcome.refresh_max_age:
        _set_refresh_cookie(response, outcome.refresh_token, outcome.refresh_max_age)
    return response
