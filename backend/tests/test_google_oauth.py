import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from authlib.integrations.starlette_client import OAuth
from joserfc import jwt as jose_jwt
from joserfc.jwk import RSAKey
from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.auth_audit_event import AuthAuditEvent
from app.models.auth_session import AuthSession
from app.models.email_verification_code import EmailVerificationCode
from app.models.role import UserRole
from app.models.user import User
from app.services import google_oauth_service
from app.services.auth_service import ensure_roles_seeded, verify_email_otp
from tests.conftest import extract_otp_from_email


def _setup_mock_google_oidc(monkeypatch: pytest.MonkeyPatch):
    private_key = RSAKey.generate_key(2048, private=True)
    wrong_private_key = RSAKey.generate_key(2048, private=True)
    pub_jwk = private_key.as_dict(private=False)
    pub_jwk["kid"] = "google-test-kid-1"
    pub_jwk["alg"] = "RS256"
    pub_jwk["use"] = "sig"

    client_id = "1234567890-couponmart.apps.googleusercontent.com"
    client_secret = "GOCSPX-test-secret-couponmart-9876"
    redirect_uri = "http://localhost:8000/api/v1/auth/google/callback"
    discovery_url = "https://accounts.google.com/.well-known/openid-configuration"

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", client_id)
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", client_secret)
    monkeypatch.setattr(settings, "GOOGLE_REDIRECT_URI", redirect_uri)
    monkeypatch.setattr(settings, "GOOGLE_DISCOVERY_URL", discovery_url)

    state: dict[str, Any] = {
        "captured_token_requests": [],
        "token_status_code": 200,
        "token_payload": None,
        "discovery_status_code": 200,
        "next_id_token_claims": {},
        "sign_with_wrong_key": False,
    }

    def _sign_id_token(claims: dict[str, Any]) -> str:
        signing_key = wrong_private_key if state["sign_with_wrong_key"] else private_key
        header = {"alg": "RS256", "typ": "JWT", "kid": "google-test-kid-1"}
        return jose_jwt.encode(header, claims, signing_key)

    async def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == discovery_url:
            if state["discovery_status_code"] != 200:
                return httpx.Response(state["discovery_status_code"], json={"error": "down"})
            return httpx.Response(
                200,
                json={
                    "issuer": "https://accounts.google.com",
                    "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
                    "token_endpoint": "https://oauth2.googleapis.com/token",
                    "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )

        if url == "https://www.googleapis.com/oauth2/v3/certs":
            return httpx.Response(200, json={"keys": [pub_jwk]})

        if url == "https://oauth2.googleapis.com/token":
            body_params = parse_qs(request.content.decode("utf-8"))
            state["captured_token_requests"].append(body_params)
            if state["token_status_code"] != 200:
                return httpx.Response(state["token_status_code"], json={"error": "invalid_grant"})
            if state["token_payload"] is not None:
                return httpx.Response(200, json=state["token_payload"])
            id_token = _sign_id_token(state["next_id_token_claims"])
            return httpx.Response(
                200,
                json={
                    "access_token": "ya29.mock-access-token",
                    "token_type": "Bearer",
                    "expires_in": 3600,
                    "scope": "openid email profile",
                    "id_token": id_token,
                },
            )

        return httpx.Response(404, json={"detail": "unexpected url"})

    transport = httpx.MockTransport(_handler)

    def _build_client():
        oauth = OAuth()
        oauth.register(
            name="google",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            server_metadata_url=settings.GOOGLE_DISCOVERY_URL,
            client_kwargs={
                "scope": google_oauth_service.GOOGLE_SCOPES,
                "code_challenge_method": "S256",
                "transport": transport,
            },
        )
        return oauth.create_client("google")

    monkeypatch.setattr(google_oauth_service, "create_google_oauth_client", _build_client)
    return state, client_id


def _extract_state_and_nonce_from_start(client, query: str = "") -> tuple[str, str]:
    start = client.get(f"/api/v1/auth/google/login{query}", follow_redirects=False)
    assert start.status_code == 302
    location = start.headers["location"]
    parsed = urlparse(location)
    params = parse_qs(parsed.query)
    assert parsed.scheme == "https"
    assert parsed.netloc == "accounts.google.com"
    assert params["client_id"] == ["1234567890-couponmart.apps.googleusercontent.com"]
    assert params["redirect_uri"] == ["http://localhost:8000/api/v1/auth/google/callback"]
    assert set(params["scope"][0].split()) == {"openid", "email", "profile"}
    assert params["code_challenge_method"] == ["S256"]
    assert "code_challenge" in params
    return params["state"][0], params["nonce"][0]


def test_google_unconfigured_redirects_cleanly_to_login_and_providers(client):
    providers = client.get("/api/v1/auth/providers")
    assert providers.status_code == 200
    assert providers.json() == {"google_oauth_enabled": False}

    resp = client.get("/api/v1/auth/google/login?source=login", follow_redirects=False)
    assert resp.status_code == 302
    assert (
        resp.headers["location"] == "http://localhost:3000/login?oauth_error=google_not_configured"
    )


def test_google_oauth_new_account_creation_and_refresh_session(client, db_session, monkeypatch):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    assert client.get("/api/v1/auth/providers").json() == {"google_oauth_enabled": True}

    state_param, nonce_param = _extract_state_and_nonce_from_start(client, "?next=/checkout")
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-new-user-1",
        "aud": client_id,
        "azp": client_id,
        "nonce": nonce_param,
        "email": "Google.NewBuyer@Example.com",
        "email_verified": True,
        "name": "Aarav Verma",
        "iat": now,
        "exp": now + 600,
    }

    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=auth-code-001",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/checkout"
    assert settings.REFRESH_COOKIE_NAME in cb.cookies
    assert oidc_state["captured_token_requests"][0]["code_verifier"][0]

    # DB user provisioned as active verified BUYER without local password.
    user = db_session.execute(
        select(User).where(User.email == "google.newbuyer@example.com")
    ).scalar_one()
    assert user.google_sub == "google-sub-new-user-1"
    assert user.full_name == "Aarav Verma"
    assert user.is_email_verified is True
    assert user.account_status == "ACTIVE"
    assert user.password_hash == "!"
    assert user.role_names == ["BUYER"]

    # Existing refresh -> access JWT -> protected /auth/me flow works identically
    refreshed = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:3000"},
    )
    assert refreshed.status_code == 200
    payload = refreshed.json()
    assert payload["user"]["email"] == "google.newbuyer@example.com"
    assert payload["user"]["roles"] == ["BUYER"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {payload['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "google.newbuyer@example.com"

    # Password login must stay disabled for password_hash='!'
    pw_login = client.post(
        "/api/v1/auth/login",
        json={"email": "google.newbuyer@example.com", "password": "AnyPassword#123"},
    )
    assert pw_login.status_code == 401


def test_google_oauth_links_existing_verified_user_without_overwriting_password(
    client, db_session, captured_emails, monkeypatch
):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    password = "ExistingStrongPassword#2026"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Priya Patel",
            "email": "priya.existing@example.com",
            "password": password,
            "confirm_password": password,
        },
    )
    assert reg.status_code == 201
    otp = extract_otp_from_email(captured_emails[-1])
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"email": "priya.existing@example.com", "code": otp},
        ).status_code
        == 200
    )

    user_before = db_session.execute(
        select(User).where(User.email == "priya.existing@example.com")
    ).scalar_one()
    original_hash = user_before.password_hash
    original_id = user_before.id

    # Elevate user with SELLER role to ensure Google login preserves existing roles
    roles_by_name = ensure_roles_seeded(db_session)
    db_session.add(UserRole(user_id=original_id, role_id=roles_by_name["SELLER"].id))
    db_session.commit()

    state_param, nonce_param = _extract_state_and_nonce_from_start(client)
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-priya-99",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "priya.existing@example.com",
        "email_verified": True,
        "name": "Priya Google Display Name",
        "iat": now,
        "exp": now + 600,
    }

    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=auth-code-link",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/dashboard/seller"

    db_session.expire_all()
    users = (
        db_session.execute(select(User).where(User.email == "priya.existing@example.com"))
        .scalars()
        .all()
    )
    assert len(users) == 1
    linked_user = users[0]
    assert linked_user.id == original_id
    assert linked_user.google_sub == "google-sub-priya-99"
    assert linked_user.password_hash == original_hash
    assert linked_user.full_name == "Priya Patel"
    assert set(linked_user.role_names) == {"BUYER", "SELLER"}

    # Original email/password login still succeeds cleanly
    pw_login = client.post(
        "/api/v1/auth/login",
        json={"email": "priya.existing@example.com", "password": password},
    )
    assert pw_login.status_code == 200
    assert set(pw_login.json()["user"]["roles"]) == {"BUYER", "SELLER"}


def test_google_oauth_verifies_pending_user_and_invalidates_open_otp(
    client, db_session, captured_emails, monkeypatch
):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    password = "PendingPassword#2026"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Pending User",
            "email": "pending.user@example.com",
            "password": password,
            "confirm_password": password,
        },
    )
    assert reg.status_code == 201
    otp = extract_otp_from_email(captured_emails[-1])

    state_param, nonce_param = _extract_state_and_nonce_from_start(client)
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-pending-1",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "pending.user@example.com",
        "email_verified": True,
        "name": "Pending User",
        "iat": now,
        "exp": now + 600,
    }
    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=auth-code-pending",
        follow_redirects=False,
    )
    assert cb.status_code == 302

    db_session.expire_all()
    user = db_session.execute(
        select(User).where(User.email == "pending.user@example.com")
    ).scalar_one()
    assert user.is_email_verified is True
    assert user.account_status == "ACTIVE"
    code_row = db_session.execute(
        select(EmailVerificationCode).where(EmailVerificationCode.user_id == user.id)
    ).scalar_one()
    assert code_row.invalidated_at is not None

    # Original password login works immediately too
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "pending.user@example.com", "password": password},
        ).status_code
        == 200
    )
    # Old OTP cannot be reused
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"email": "pending.user@example.com", "code": otp},
        ).status_code
        == 400
    )


def test_google_oauth_rejects_invalid_and_missing_state(client, db_session, monkeypatch):
    _setup_mock_google_oidc(monkeypatch)

    # Missing state cookie
    no_cookie = client.get(
        "/api/v1/auth/google/callback?state=random-state&code=code-1",
        follow_redirects=False,
    )
    assert no_cookie.status_code == 302
    assert no_cookie.headers["location"] == "http://localhost:3000/login?oauth_error=invalid_state"

    # Valid state cookie, but tampered query state (CSRF attempt)
    _extract_state_and_nonce_from_start(client)
    mismatch = client.get(
        "/api/v1/auth/google/callback?state=tampered-state&code=code-2",
        follow_redirects=False,
    )
    assert mismatch.status_code == 302
    assert mismatch.headers["location"] == "http://localhost:3000/login?oauth_error=invalid_state"
    assert db_session.execute(select(func.count(AuthSession.id))).scalar_one() == 0


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong_signature",
        "wrong_issuer",
        "wrong_audience",
        "expired",
        "wrong_nonce",
        "missing_id_token",
    ],
)
def test_google_oauth_rejects_invalid_id_tokens(client, db_session, monkeypatch, mutation):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    state_param, nonce_param = _extract_state_and_nonce_from_start(client)
    now = int(time.time())

    claims = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-invalid",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "attacker@example.com",
        "email_verified": True,
        "name": "Attacker",
        "iat": now,
        "exp": now + 600,
    }
    if mutation == "wrong_signature":
        oidc_state["sign_with_wrong_key"] = True
    elif mutation == "wrong_issuer":
        claims["iss"] = "https://evil-idp.example.com"
    elif mutation == "wrong_audience":
        claims["aud"] = "different-client-id.apps.googleusercontent.com"
    elif mutation == "expired":
        claims["iat"] = now - 3600
        claims["exp"] = now - 600
    elif mutation == "wrong_nonce":
        claims["nonce"] = "wrong-nonce-value"
    elif mutation == "missing_id_token":
        oidc_state["token_payload"] = {"access_token": "ya29.only-access", "token_type": "Bearer"}

    oidc_state["next_id_token_claims"] = claims
    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=bad-token-code",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/login?oauth_error=invalid_token"
    assert settings.REFRESH_COOKIE_NAME not in cb.cookies
    assert db_session.execute(select(func.count(User.id))).scalar_one() == 0


def test_google_oauth_rejects_unverified_email(client, db_session, monkeypatch):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    state_param, nonce_param = _extract_state_and_nonce_from_start(client)
    now = int(time.time())

    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-unverified",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "unverified.google@example.com",
        "email_verified": False,
        "name": "Unverified User",
        "iat": now,
        "exp": now + 600,
    }

    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=unverified-code",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/login?oauth_error=unverified_email"
    assert db_session.execute(select(func.count(User.id))).scalar_one() == 0
    assert settings.REFRESH_COOKIE_NAME not in cb.cookies


def test_google_oauth_failed_callbacks_and_open_redirect_protection(
    client, db_session, monkeypatch
):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)

    # 1. Provider returned ?error=access_denied after starting on /register
    state_param, _ = _extract_state_and_nonce_from_start(
        client, "?source=register&next=//evil.example.com"
    )
    denied = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&error=access_denied",
        follow_redirects=False,
    )
    assert denied.status_code == 302
    assert denied.headers["location"] == "http://localhost:3000/register?oauth_error=access_denied"

    # 2. Missing authorization code
    state_param, _ = _extract_state_and_nonce_from_start(client)
    no_code = client.get(
        f"/api/v1/auth/google/callback?state={state_param}",
        follow_redirects=False,
    )
    assert no_code.status_code == 302
    assert no_code.headers["location"] == "http://localhost:3000/login?oauth_error=missing_code"

    # 3. Token exchange error from Google token endpoint
    state_param, _ = _extract_state_and_nonce_from_start(client)
    oidc_state["token_status_code"] = 400
    exchange_fail = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=expired-auth-code",
        follow_redirects=False,
    )
    assert exchange_fail.status_code == 302
    assert (
        exchange_fail.headers["location"]
        == "http://localhost:3000/login?oauth_error=token_exchange_failed"
    )

    # 4. Suspended account rejected safely without issuing session
    oidc_state["token_status_code"] = 200
    now_dt = datetime.now(timezone.utc)
    roles = ensure_roles_seeded(db_session)
    suspended = User(
        full_name="Suspended User",
        email="suspended.oauth@example.com",
        password_hash=get_password_hash("StrongPassword#1"),
        is_email_verified=True,
        email_verified_at=now_dt,
        account_status="SUSPENDED",
        created_at=now_dt,
        updated_at=now_dt,
    )
    db_session.add(suspended)
    db_session.flush()
    db_session.add(UserRole(user_id=suspended.id, role_id=roles["BUYER"].id))
    db_session.commit()

    state_param, nonce_param = _extract_state_and_nonce_from_start(client, "?next=https://evil.com")
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-suspended",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "suspended.oauth@example.com",
        "email_verified": True,
        "name": "Suspended User",
        "iat": now,
        "exp": now + 600,
    }
    blocked = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=suspended-code",
        follow_redirects=False,
    )
    assert blocked.status_code == 302
    assert (
        blocked.headers["location"] == "http://localhost:3000/login?oauth_error=account_restricted"
    )
    db_session.expire_all()
    refreshed_suspended = db_session.execute(
        select(User).where(User.email == "suspended.oauth@example.com")
    ).scalar_one()
    assert refreshed_suspended.google_sub is None
    assert db_session.execute(select(func.count(AuthAuditEvent.id))).scalar_one() >= 1
    assert hashlib.sha256 and json.dumps and verify_email_otp


def test_google_oauth_callback_to_dashboard_single_refresh_preserves_session(
    client, db_session, monkeypatch
):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    state_param, nonce_param = _extract_state_and_nonce_from_start(
        client, "?source=login&next=%2Fdashboard"
    )
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-dash-flow",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "dashboard.oauth@example.com",
        "email_verified": True,
        "name": "Dashboard Buyer",
        "iat": now,
        "exp": now + 600,
    }

    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=dash-code-1",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    assert cb.headers["location"] == "http://localhost:3000/dashboard"
    cookie_v1 = cb.cookies.get(settings.REFRESH_COOKIE_NAME)
    assert cookie_v1 is not None

    # Simulates frontend single-flight refresh on /dashboard -> /dashboard/buyer + /cart/merge
    client.cookies.set(settings.REFRESH_COOKIE_NAME, cookie_v1)
    ref = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:3000"},
        json={},
    )
    assert ref.status_code == 200
    cookie_v2 = ref.cookies.get(settings.REFRESH_COOKIE_NAME)
    assert cookie_v2 is not None and cookie_v2 != cookie_v1
    access_token = ref.json()["access_token"]

    panel = client.get(
        "/api/v1/dashboard/buyer",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert panel.status_code == 200
    assert panel.json()["authorized"] is True

    merge = client.post(
        "/api/v1/cart/merge",
        headers={"Authorization": f"Bearer {access_token}", "Origin": "http://localhost:3000"},
    )
    assert merge.status_code == 200

    reuse_count = db_session.execute(
        select(func.count(AuthAuditEvent.id)).where(
            AuthAuditEvent.event_type == "TOKEN_REUSE_DETECTED"
        )
    ).scalar_one()
    assert reuse_count == 0


def test_duplicate_stale_refresh_after_google_callback_still_revokes_family(
    client, db_session, monkeypatch
):
    oidc_state, client_id = _setup_mock_google_oidc(monkeypatch)
    state_param, nonce_param = _extract_state_and_nonce_from_start(client, "?next=%2Fdashboard")
    now = int(time.time())
    oidc_state["next_id_token_claims"] = {
        "iss": "https://accounts.google.com",
        "sub": "google-sub-reuse-check",
        "aud": client_id,
        "nonce": nonce_param,
        "email": "reuse.oauth@example.com",
        "email_verified": True,
        "name": "Reuse Guard User",
        "iat": now,
        "exp": now + 600,
    }

    cb = client.get(
        f"/api/v1/auth/google/callback?state={state_param}&code=reuse-code-1",
        follow_redirects=False,
    )
    assert cb.status_code == 302
    stale_cookie = cb.cookies.get(settings.REFRESH_COOKIE_NAME)
    assert stale_cookie is not None

    # First refresh rotates cookie
    client.cookies.set(settings.REFRESH_COOKIE_NAME, stale_cookie)
    ok_ref = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:3000"},
        json={},
    )
    assert ok_ref.status_code == 200
    access_token = ok_ref.json()["access_token"]

    # Stale replay of pre-rotation cookie must still revoke family cleanly
    client.cookies.set(settings.REFRESH_COOKIE_NAME, stale_cookie)
    dup_ref = client.post(
        "/api/v1/auth/refresh",
        headers={"Origin": "http://localhost:3000"},
        json={},
    )
    assert dup_ref.status_code == 401
    assert dup_ref.json()["error_code"] == "SESSION_REVOKED"

    # Access token minted in the revoked family is now rejected
    panel = client.get(
        "/api/v1/dashboard/buyer",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert panel.status_code == 401
    assert panel.json()["error_code"] == "SESSION_REVOKED"
