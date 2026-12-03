from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.core.config import settings
from app.core.permissions import AccountStatus
from app.core.security import create_access_token
from app.models.auth_audit_event import AuthAuditEvent
from app.models.auth_session import AuthSession
from app.models.user import User
from app.utils.datetime_utils import utcnow
from tests.conftest import extract_otp_from_email


def _register_and_verify(client, captured_emails, email: str = "buyer@example.com") -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Verified Buyer",
            "email": email,
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
        },
    )
    assert reg.status_code == 201
    otp = extract_otp_from_email(captured_emails[-1])
    ver = client.post("/api/v1/auth/verify-email", json={"email": email, "code": otp})
    assert ver.status_code == 200
    return email


def test_unverified_suspended_and_disabled_users_cannot_login(client, db_session, captured_emails):
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Unverified User",
            "email": "pending@example.com",
            "password": "StrongPassword#2026",
            "confirm_password": "StrongPassword#2026",
        },
    )
    unverified_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "StrongPassword#2026"},
    )
    assert unverified_login.status_code == 403
    assert unverified_login.json()["error_code"] == "EMAIL_NOT_VERIFIED"
    assert "access_token" not in unverified_login.json()
    assert settings.REFRESH_COOKIE_NAME not in unverified_login.cookies

    # Verify user, then test SUSPENDED and DISABLED
    otp = extract_otp_from_email(captured_emails[0])
    assert (
        client.post(
            "/api/v1/auth/verify-email", json={"email": "pending@example.com", "code": otp}
        ).status_code
        == 200
    )

    user = db_session.execute(select(User).where(User.email == "pending@example.com")).scalar_one()
    user.account_status = AccountStatus.SUSPENDED.value
    db_session.commit()

    suspended_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "StrongPassword#2026"},
    )
    assert suspended_login.status_code == 403
    assert suspended_login.json()["error_code"] == "ACCOUNT_SUSPENDED"

    user.account_status = AccountStatus.DISABLED.value
    db_session.commit()
    disabled_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "StrongPassword#2026"},
    )
    assert disabled_login.status_code == 403
    assert disabled_login.json()["error_code"] == "ACCOUNT_DISABLED"


def test_login_wrong_credentials_and_bruteforce_rate_limit(client, captured_emails):
    _register_and_verify(client, captured_emails, "brute@example.com")

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "WrongPassword#1"},
    )
    assert unknown.status_code == 401
    assert unknown.json()["message"] == "Invalid email or password."

    for _ in range(5):
        wrong = client.post(
            "/api/v1/auth/login",
            json={"email": "brute@example.com", "password": "WrongPassword#1"},
        )
        assert wrong.status_code == 401

    throttled = client.post(
        "/api/v1/auth/login",
        json={"email": "brute@example.com", "password": "StrongPassword#2026"},
    )
    assert throttled.status_code == 429
    assert throttled.json()["error_code"] == "LOGIN_RATE_LIMITED"
    assert "Retry-After" in throttled.headers


def test_login_refresh_rotation_reuse_detection_and_logout_revocation(
    client, db_session, captured_emails
):
    _register_and_verify(client, captured_emails, "session@example.com")

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "SESSION@example.com",
            "password": "StrongPassword#2026",
            "remember_me": True,
        },
    )
    assert login.status_code == 200
    login_data = login.json()
    access_token = login_data["access_token"]
    assert "refresh_token" not in login_data
    assert login_data["user"]["email"] == "session@example.com"
    assert "password_hash" not in login_data["user"]

    refresh_cookie_1 = login.cookies.get(settings.REFRESH_COOKIE_NAME)
    assert refresh_cookie_1 is not None

    # /auth/me works with Bearer access token
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "session@example.com"

    # Refresh rotates token and sets a new cookie
    client.cookies.set(settings.REFRESH_COOKIE_NAME, refresh_cookie_1)
    refreshed = client.post("/api/v1/auth/refresh", json={})
    assert refreshed.status_code == 200
    new_access_token = refreshed.json()["access_token"]
    refresh_cookie_2 = refreshed.cookies.get(settings.REFRESH_COOKIE_NAME)
    assert refresh_cookie_2 is not None and refresh_cookie_2 != refresh_cookie_1
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access_token}"}
        ).status_code
        == 200
    )

    # Replaying old rotated refresh token triggers token family revocation
    client.cookies.set(settings.REFRESH_COOKIE_NAME, refresh_cookie_1)
    replayed = client.post("/api/v1/auth/refresh", json={})
    assert replayed.status_code == 401
    assert replayed.json()["error_code"] == "SESSION_REVOKED"
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access_token}"}
        ).status_code
        == 401
    )

    # Even the newly rotated cookie is now revoked due to reuse detection
    client.cookies.set(settings.REFRESH_COOKIE_NAME, refresh_cookie_2)
    after_reuse = client.post("/api/v1/auth/refresh", json={})
    assert after_reuse.status_code == 401

    # Re-login and verify logout invalidates BOTH refresh cookie and active access token
    login_2 = client.post(
        "/api/v1/auth/login",
        json={"email": "session@example.com", "password": "StrongPassword#2026"},
    )
    assert login_2.status_code == 200
    token_2 = login_2.json()["access_token"]
    cookie_2 = login_2.cookies.get(settings.REFRESH_COOKIE_NAME)

    client.cookies.set(settings.REFRESH_COOKIE_NAME, cookie_2)
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token_2}"},
    )
    assert logout_resp.status_code == 200
    assert "Clear-Site-Data" in logout_resp.headers

    # Active access token is immediately rejected after logout
    me_after_logout = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_2}"})
    assert me_after_logout.status_code == 401
    assert me_after_logout.json()["error_code"] == "SESSION_REVOKED"

    # Repeated logout is idempotent
    repeat_logout = client.post("/api/v1/auth/logout")
    assert repeat_logout.status_code == 200

    # Verify raw refresh tokens are never persisted in DB
    sessions = db_session.execute(select(AuthSession)).scalars().all()
    assert all(s.refresh_token_hash != cookie_2 for s in sessions)
    assert any(
        e.event_type == "TOKEN_REUSE_DETECTED"
        for e in db_session.execute(select(AuthAuditEvent)).scalars().all()
    )


def test_expired_and_tampered_tokens_and_expired_refresh_rejected(
    client, db_session, captured_emails
):
    _register_and_verify(client, captured_emails, "tokens@example.com")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tokens@example.com", "password": "StrongPassword#2026"},
    )
    assert login.status_code == 200
    user_id = login.json()["user"]["id"]
    session = db_session.execute(
        select(AuthSession).where(AuthSession.user_id == user_id)
    ).scalar_one()

    expired_jwt, _ = create_access_token(
        user_id,
        session.id,
        ["BUYER"],
        expires_delta=timedelta(seconds=-10),
    )
    expired_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_jwt}"})
    assert expired_resp.status_code == 401
    assert expired_resp.json()["error_code"] == "TOKEN_EXPIRED"

    tampered_resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert tampered_resp.status_code == 401
    assert tampered_resp.json()["error_code"] == "INVALID_TOKEN"

    # Expire refresh session in DB
    session.expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()
    client.cookies.set(
        settings.REFRESH_COOKIE_NAME, login.cookies.get(settings.REFRESH_COOKIE_NAME)
    )
    refresh_resp = client.post("/api/v1/auth/refresh", json={})
    assert refresh_resp.status_code == 401
    assert refresh_resp.json()["error_code"] == "SESSION_EXPIRED"


def test_csrf_origin_rejection_and_controlled_db_failure(client, monkeypatch: pytest.MonkeyPatch):
    csrf_resp = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "https://evil.attacker.example"},
    )
    assert csrf_resp.status_code == 403
    assert csrf_resp.json()["error_code"] == "CSRF_ORIGIN_MISMATCH"

    from app.api.routes import auth as auth_routes

    def db_boom(*args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(auth_routes.auth_service, "login_user", db_boom)
    boom_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "any@example.com", "password": "StrongPassword#2026"},
    )
    assert boom_resp.status_code == 503
    assert boom_resp.json()["error_code"] == "DATABASE_UNAVAILABLE"
    assert "connection refused" not in boom_resp.text


def test_logout_with_expired_access_token_still_revokes_cookie_session(
    client, db_session, captured_emails
):
    _register_and_verify(client, captured_emails, "expiredlogout@example.com")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "expiredlogout@example.com", "password": "StrongPassword#2026"},
    )
    assert login.status_code == 200
    user_id = login.json()["user"]["id"]
    refresh_cookie = login.cookies.get(settings.REFRESH_COOKIE_NAME)
    session = db_session.execute(
        select(AuthSession).where(AuthSession.user_id == user_id)
    ).scalar_one()

    expired_jwt, _ = create_access_token(
        user_id,
        session.id,
        ["BUYER"],
        expires_delta=timedelta(seconds=-30),
    )

    client.cookies.set(settings.REFRESH_COOKIE_NAME, refresh_cookie)
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {expired_jwt}"},
    )
    assert logout_resp.status_code == 200
    assert "Clear-Site-Data" in logout_resp.headers
    set_cookie_header = logout_resp.headers.get("set-cookie", "")
    assert settings.REFRESH_COOKIE_NAME in set_cookie_header

    db_session.refresh(session)
    assert session.revoked_at is not None
    assert session.revoked_reason == "USER_LOGOUT"

    # Reusing the revoked refresh cookie must remain rejected
    client.cookies.set(settings.REFRESH_COOKIE_NAME, refresh_cookie)
    replay_resp = client.post("/api/v1/auth/refresh", json={})
    assert replay_resp.status_code == 401
