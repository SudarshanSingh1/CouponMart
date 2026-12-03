from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.permissions import AccountStatus, RoleName
from app.core.security import verify_password
from app.models.auth_audit_event import AuthAuditEvent
from app.models.email_verification_code import EmailVerificationCode
from app.models.rate_limit import RateLimitBucket
from app.models.user import User
from app.services.email_service import email_service
from app.utils.datetime_utils import utcnow
from tests.conftest import extract_otp_from_email


def _valid_register_payload(
    email: str = "Alice.Buyer@Example.COM", name: str = "  Alice   Buyer  "
):
    return {
        "full_name": name,
        "email": email,
        "password": "StrongPassword#2026",
        "confirm_password": "StrongPassword#2026",
    }


def test_registration_creates_unverified_buyer_hashes_password_and_otp(
    client, db_session, captured_emails
):
    resp = client.post("/api/v1/auth/register", json=_valid_register_payload())
    assert resp.status_code == 201
    data = resp.json()
    assert data["requires_email_verification"] is True
    assert data["email_masked"] == "al*****@example.com"
    assert "access_token" not in data
    assert "refresh_token" not in data
    assert settings.REFRESH_COOKIE_NAME not in resp.cookies

    assert len(captured_emails) == 1
    sent_email = captured_emails[0]
    assert sent_email["to"] == "alice.buyer@example.com"
    assert "Alice Buyer" in sent_email["html"]
    assert "Never share this code" in sent_email["html"]
    otp = extract_otp_from_email(sent_email)
    assert len(otp) == 6 and otp.isdigit()
    assert otp not in resp.text

    user = db_session.execute(
        select(User).where(User.email == "alice.buyer@example.com")
    ).scalar_one()
    assert user.full_name == "Alice Buyer"
    assert user.is_email_verified is False
    assert user.email_verified_at is None
    assert user.account_status == AccountStatus.PENDING_VERIFICATION.value
    assert user.role_names == [RoleName.BUYER.value]
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password("StrongPassword#2026", user.password_hash)

    code_row = db_session.execute(
        select(EmailVerificationCode).where(EmailVerificationCode.user_id == user.id)
    ).scalar_one()
    assert code_row.code_hash != otp
    assert otp not in code_row.code_hash
    assert code_row.purpose == "EMAIL_VERIFICATION"
    assert code_row.attempts == 0
    assert code_row.consumed_at is None

    events = db_session.execute(select(AuthAuditEvent)).scalars().all()
    assert any(e.event_type == "USER_REGISTERED" and e.outcome == "SUCCESS" for e in events)
    assert all(otp not in str(e.details or "") for e in events)


def test_registration_validation_errors(client):
    cases = [
        {
            "full_name": " ",
            "email": "a@b.com",
            "password": "StrongPassword#1",
            "confirm_password": "StrongPassword#1",
        },
        {
            "full_name": "Alice",
            "email": "not-an-email",
            "password": "StrongPassword#1",
            "confirm_password": "StrongPassword#1",
        },
        {"full_name": "Alice", "email": "a@b.com", "password": "weak", "confirm_password": "weak"},
        {
            "full_name": "Alice",
            "email": "a@b.com",
            "password": "StrongPassword#1",
            "confirm_password": "Mismatch#1",
        },
        {
            "email": "a@b.com",
            "password": "StrongPassword#1",
            "confirm_password": "StrongPassword#1",
        },
    ]
    for payload in cases:
        resp = client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 422


def test_duplicate_email_case_variations_rejected(client):
    first = client.post(
        "/api/v1/auth/register", json=_valid_register_payload("CaseTest@Example.com")
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/auth/register", json=_valid_register_payload("casetest@example.com")
    )
    assert second.status_code == 409
    assert second.json()["error_code"] == "EMAIL_ALREADY_EXISTS"


def test_registration_fails_cleanly_when_email_unconfigured_or_provider_down(
    client, db_session, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "EMAIL_API_KEY", "your-email-provider-api-key")
    resp = client.post(
        "/api/v1/auth/register", json=_valid_register_payload("noconfig@example.com")
    )
    assert resp.status_code == 503
    assert resp.json()["error_code"] == "EMAIL_SERVICE_UNCONFIGURED"
    assert (
        db_session.execute(
            select(User).where(User.email == "noconfig@example.com")
        ).scalar_one_or_none()
        is None
    )

    monkeypatch.setattr(settings, "EMAIL_API_KEY", "re_test_mock_key_configured")

    class TimeoutClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            raise httpx.TimeoutException("provider timeout")

    import types

    from app.services.email_service import EmailService

    monkeypatch.setattr("app.services.email_service.httpx.Client", TimeoutClient)
    monkeypatch.setattr(
        email_service,
        "_send_via_resend",
        types.MethodType(EmailService._send_via_resend, email_service),
    )

    timeout_resp = client.post(
        "/api/v1/auth/register", json=_valid_register_payload("retry@example.com")
    )
    assert timeout_resp.status_code == 503
    assert timeout_resp.json()["error_code"] == "EMAIL_DELIVERY_FAILED"
    assert (
        db_session.execute(
            select(User).where(User.email == "retry@example.com")
        ).scalar_one_or_none()
        is None
    )

    # Registration retry after partial failure succeeds cleanly
    monkeypatch.setattr(
        email_service,
        "_send_via_resend",
        lambda recipient_email, subject, html_body, text_body: "mock-retry-ok",
    )
    retry_resp = client.post(
        "/api/v1/auth/register", json=_valid_register_payload("retry@example.com")
    )
    assert retry_resp.status_code == 201


def test_otp_leading_zeros_and_successful_verification_does_not_autologin(
    client, db_session, captured_emails, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("app.services.auth_service.generate_numeric_otp", lambda length=6: "004812")
    reg = client.post("/api/v1/auth/register", json=_valid_register_payload("zeros@example.com"))
    assert reg.status_code == 201
    assert extract_otp_from_email(captured_emails[0]) == "004812"

    verify = client.post(
        "/api/v1/auth/verify-email",
        json={"email": "ZEROS@example.com", "code": "004812"},
    )
    assert verify.status_code == 200
    body = verify.json()
    assert body["verified"] is True
    assert body["redirect_to"] == "/login"
    assert "access_token" not in body
    assert settings.REFRESH_COOKIE_NAME not in verify.cookies

    user = db_session.execute(select(User).where(User.email == "zeros@example.com")).scalar_one()
    assert user.is_email_verified is True
    assert user.email_verified_at is not None
    assert user.account_status == AccountStatus.ACTIVE.value

    # Reusing already-consumed OTP / re-verifying verified account fails cleanly
    reuse = client.post(
        "/api/v1/auth/verify-email", json={"email": "zeros@example.com", "code": "004812"}
    )
    assert reuse.status_code == 400


def test_otp_five_incorrect_attempts_locks_sixth_correct_attempt(
    client, captured_emails, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("app.services.auth_service.generate_numeric_otp", lambda length=6: "123456")
    assert (
        client.post(
            "/api/v1/auth/register", json=_valid_register_payload("attempts@example.com")
        ).status_code
        == 201
    )

    for i in range(4):
        bad = client.post(
            "/api/v1/auth/verify-email", json={"email": "attempts@example.com", "code": "999999"}
        )
        assert bad.status_code == 400
        assert bad.json()["attempts_remaining"] == 4 - i

    fifth = client.post(
        "/api/v1/auth/verify-email", json={"email": "attempts@example.com", "code": "999999"}
    )
    assert fifth.status_code == 400
    assert fifth.json()["error_code"] == "OTP_MAX_ATTEMPTS_EXCEEDED"

    sixth = client.post(
        "/api/v1/auth/verify-email", json={"email": "attempts@example.com", "code": "123456"}
    )
    assert sixth.status_code == 429
    assert sixth.json()["error_code"] == "OTP_MAX_ATTEMPTS_EXCEEDED"


def test_expired_wrong_user_and_wrong_purpose_otp_rejected(client, db_session, captured_emails):
    assert (
        client.post(
            "/api/v1/auth/register", json=_valid_register_payload("u1@example.com")
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/auth/register", json=_valid_register_payload("u2@example.com")
        ).status_code
        == 201
    )
    otp_u1 = extract_otp_from_email(captured_emails[0])

    # Wrong user's OTP
    wrong_user = client.post(
        "/api/v1/auth/verify-email", json={"email": "u2@example.com", "code": otp_u1}
    )
    assert wrong_user.status_code == 400

    # Wrong purpose code
    user2 = db_session.execute(select(User).where(User.email == "u2@example.com")).scalar_one()
    code2 = db_session.execute(
        select(EmailVerificationCode).where(EmailVerificationCode.user_id == user2.id)
    ).scalar_one()
    code2.purpose = "PASSWORD_RESET"
    db_session.commit()

    wrong_purpose = client.post(
        "/api/v1/auth/verify-email",
        json={"email": "u2@example.com", "code": extract_otp_from_email(captured_emails[1])},
    )
    assert wrong_purpose.status_code == 400
    assert wrong_purpose.json()["error_code"] == "OTP_NOT_FOUND"

    # Expired OTP
    user1 = db_session.execute(select(User).where(User.email == "u1@example.com")).scalar_one()
    code1 = db_session.execute(
        select(EmailVerificationCode).where(EmailVerificationCode.user_id == user1.id)
    ).scalar_one()
    code1.expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()

    expired = client.post(
        "/api/v1/auth/verify-email", json={"email": "u1@example.com", "code": otp_u1}
    )
    assert expired.status_code == 400
    assert expired.json()["error_code"] == "OTP_EXPIRED"


def test_resend_cooldown_invalidates_old_code_and_preserves_state_on_provider_failure(
    client, db_session, captured_emails, monkeypatch: pytest.MonkeyPatch
):
    assert (
        client.post(
            "/api/v1/auth/register", json=_valid_register_payload("resend@example.com")
        ).status_code
        == 201
    )
    first_otp = extract_otp_from_email(captured_emails[0])

    # Immediate resend violates 60s cooldown
    too_soon = client.post("/api/v1/auth/resend-verification", json={"email": "resend@example.com"})
    assert too_soon.status_code == 429
    assert too_soon.json()["error_code"] == "RESEND_COOLDOWN_ACTIVE"

    # Simulate cooldown expiry in DB
    user = db_session.execute(select(User).where(User.email == "resend@example.com")).scalar_one()
    code_row = db_session.execute(
        select(EmailVerificationCode).where(EmailVerificationCode.user_id == user.id)
    ).scalar_one()
    code_row.created_at = utcnow() - timedelta(seconds=65)
    db_session.query(RateLimitBucket).delete()
    db_session.commit()

    # Provider failure preserves old OTP and does not create duplicate active codes
    def failing_send(*args, **kwargs):
        from app.core.exceptions import EmailDeliveryError

        raise EmailDeliveryError("Provider failed")

    original_send = email_service.send_verification_otp
    monkeypatch.setattr(email_service, "send_verification_otp", failing_send)
    failed_resend = client.post(
        "/api/v1/auth/resend-verification", json={"email": "resend@example.com"}
    )
    assert failed_resend.status_code == 503

    active_codes_after_fail = (
        db_session.execute(
            select(EmailVerificationCode).where(
                EmailVerificationCode.user_id == user.id,
                EmailVerificationCode.consumed_at.is_(None),
                EmailVerificationCode.invalidated_at.is_(None),
            )
        )
        .scalars()
        .all()
    )
    assert len(active_codes_after_fail) == 1
    assert active_codes_after_fail[0].id == code_row.id

    # Restore provider and resend cleanly -> invalidates old code
    monkeypatch.setattr(email_service, "send_verification_otp", original_send)
    ok_resend = client.post(
        "/api/v1/auth/resend-verification", json={"email": "resend@example.com"}
    )
    assert ok_resend.status_code == 200
    assert len(captured_emails) == 2
    second_otp = extract_otp_from_email(captured_emails[1])

    # Old code must fail; new code must succeed
    old_attempt = client.post(
        "/api/v1/auth/verify-email", json={"email": "resend@example.com", "code": first_otp}
    )
    assert old_attempt.status_code == 400

    new_attempt = client.post(
        "/api/v1/auth/verify-email", json={"email": "resend@example.com", "code": second_otp}
    )
    assert new_attempt.status_code == 200


def test_resend_unknown_email_does_not_leak_account_existence(client, captured_emails):
    resp = client.post("/api/v1/auth/resend-verification", json={"email": "nobody@example.com"})
    assert resp.status_code == 200
    assert "If an unverified account exists" in resp.json()["message"]
    assert len(captured_emails) == 0


def test_concurrent_verification_requests_only_one_succeeds(client, captured_emails):
    assert (
        client.post(
            "/api/v1/auth/register", json=_valid_register_payload("race@example.com")
        ).status_code
        == 201
    )
    otp = extract_otp_from_email(captured_emails[0])

    def submit():
        return client.post(
            "/api/v1/auth/verify-email", json={"email": "race@example.com", "code": otp}
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: submit(), range(2)))

    statuses = sorted(r.status_code for r in results)
    assert statuses == [200, 400]
