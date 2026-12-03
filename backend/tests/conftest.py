import re
import types
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.core.config import settings
from app.db import session as db_session_module
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services.auth_service import ensure_roles_seeded
from app.services.email_service import email_service


@pytest.fixture()
def test_db_engine(tmp_path: Path):
    db_file = tmp_path / "test_couponmart.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with TestingSessionLocal() as db:
        ensure_roles_seeded(db)
        db.commit()

    yield engine, TestingSessionLocal
    engine.dispose()


@pytest.fixture()
def db_session(test_db_engine) -> Generator[Session, None, None]:
    _, TestingSessionLocal = test_db_engine
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def configure_test_settings(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "test")
    monkeypatch.setattr(settings, "PROMO_ENTITLEMENTS_ENABLED", False)
    monkeypatch.setattr(
        settings,
        "AUTH_SECRET",
        "test-only-signing-secret-with-at-least-48-characters-123456",
    )
    monkeypatch.setattr(settings, "COOKIE_SECURE", False)
    monkeypatch.setattr(settings, "COOKIE_SAMESITE", "lax")
    monkeypatch.setattr(settings, "EMAIL_PROVIDER", "resend")
    monkeypatch.setattr(settings, "EMAIL_API_KEY", "re_test_mock_key_configured")
    monkeypatch.setattr(settings, "EMAIL_FROM_ADDRESS", "verify@couponmart.test")
    monkeypatch.setattr(settings, "EMAIL_FROM_NAME", "CouponMart")
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "CORS_ORIGINS", ["http://localhost:3000", "http://testserver"])
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", None)
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", None)
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", None)
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", None)
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", None)
    monkeypatch.setattr(settings, "GOOGLE_REDIRECT_URI", None)


@pytest.fixture()
def captured_emails(monkeypatch: pytest.MonkeyPatch):
    sent: list[dict[str, str]] = []

    def fake_send_via_resend(
        self,
        recipient_email: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> str:
        sent.append(
            {
                "to": recipient_email,
                "subject": subject,
                "html": html_body,
                "text": text_body,
            }
        )
        return f"mock-msg-{len(sent)}"

    monkeypatch.setattr(
        email_service,
        "_send_via_resend",
        types.MethodType(fake_send_via_resend, email_service),
    )
    return sent


@pytest.fixture()
def client(
    test_db_engine,
    configure_test_settings,
    captured_emails,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    _, TestingSessionLocal = test_db_engine

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    @contextmanager
    def override_session_local():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(db_session_module, "SessionLocal", override_session_local)
    monkeypatch.setattr(main_module, "SessionLocal", override_session_local)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def extract_otp_from_email(email_payload: dict[str, str]) -> str:
    match = re.search(r"Verification code:\s*(\d{6})", email_payload["text"])
    assert match is not None, "Could not find 6-digit OTP in email text body"
    return match.group(1)
