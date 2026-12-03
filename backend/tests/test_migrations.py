from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

from app.core.config import Settings


def test_alembic_single_head_and_fresh_and_legacy_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    db_path = tmp_path / "alembic_verify.db"
    db_url = f"sqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    from app.core import config as config_module

    monkeypatch.setattr(config_module.settings, "DATABASE_URL", db_url)

    backend_dir = Path(__file__).resolve().parent.parent
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))

    script = ScriptDirectory.from_config(alembic_cfg)
    heads = script.get_heads()
    assert len(heads) == 1

    # Step 1: Migrate to pre-Phase-1 schema and insert a legacy row
    command.upgrade(alembic_cfg, "c3f61bea163e")
    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (email, is_active, is_superuser) "
                "VALUES ('LegacyAdmin@Example.com', 0, 1)"
            )
        )

    # Step 2: Upgrade to head and confirm schema, role seeding, and legacy data migration
    command.upgrade(alembic_cfg, "head")
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {
        "users",
        "roles",
        "user_roles",
        "email_verification_codes",
        "auth_sessions",
        "auth_audit_events",
        "rate_limit_buckets",
        "categories",
        "brands",
        "catalog_products",
        "seller_profiles",
        "promotional_banners",
        "coupon_definitions",
        "coupon_listings",
        "coupon_inventory_items",
        "carts",
        "cart_items",
        "orders",
        "order_items",
        "payment_records",
        "wishlist_items",
        "user_notifications",
    }.issubset(tables)

    with engine.connect() as conn:
        order_cols = {col["name"] for col in inspector.get_columns("orders")}
        assert {"celebration_seen_at", "celebration_completed_at"}.issubset(order_cols)
        payment_cols = {col["name"] for col in inspector.get_columns("payment_records")}
        assert {"user_id", "captured_at"}.issubset(payment_cols)

        role_names = {row[0] for row in conn.execute(text("SELECT name FROM roles")).fetchall()}
        assert role_names == {"BUYER", "SELLER", "ADMIN", "SUPER_ADMIN"}

        cat_count = conn.execute(
            text("SELECT COUNT(*) FROM categories WHERE parent_id IS NULL")
        ).scalar_one()
        assert cat_count == 9
        brand_count = conn.execute(text("SELECT COUNT(*) FROM brands")).scalar_one()
        assert brand_count >= 14

        migrated_user = conn.execute(text("SELECT email, account_status FROM users")).fetchone()
        assert migrated_user == ("legacyadmin@example.com", "DISABLED")

        migrated_role = conn.execute(
            text("SELECT r.name FROM user_roles ur JOIN roles r ON r.id = ur.role_id")
        ).fetchone()
        assert migrated_role == ("SUPER_ADMIN",)

    # Step 3: Downgrade and upgrade again
    command.downgrade(alembic_cfg, "c3f61bea163e")
    command.upgrade(alembic_cfg, "head")
    engine.dispose()


def test_production_config_validation_rejects_insecure_defaults():
    valid_neon_url = "postgresql://user:pass@ep-test-pooler.aws.neon.tech/neondb?sslmode=require"

    with pytest.raises(ValueError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL=valid_neon_url,
            AUTH_SECRET="your-session-secret",
            FRONTEND_URL="https://couponmart.com",
            CORS_ORIGINS=["https://couponmart.com"],
            COOKIE_SECURE=True,
        )

    with pytest.raises(ValueError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL=valid_neon_url,
            AUTH_SECRET="a" * 40,
            FRONTEND_URL="http://localhost:3000",
            CORS_ORIGINS=["https://couponmart.com"],
            COOKIE_SECURE=True,
        )

    with pytest.raises(ValueError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL=valid_neon_url,
            AUTH_SECRET="a" * 40,
            FRONTEND_URL="https://couponmart.com",
            CORS_ORIGINS=["*"],
            COOKIE_SECURE=True,
        )

    with pytest.raises(ValueError):
        Settings(
            ENVIRONMENT="production",
            DATABASE_URL=valid_neon_url,
            AUTH_SECRET="a" * 40,
            FRONTEND_URL="https://couponmart.com",
            CORS_ORIGINS=["https://couponmart.com"],
            COOKIE_SECURE=True,
            GOOGLE_CLIENT_ID="google-prod-id",
            GOOGLE_CLIENT_SECRET="google-prod-secret",
            GOOGLE_REDIRECT_URI="http://localhost:8000/api/v1/auth/google/callback",
        )


def test_database_config_enforces_neon_postgresql_without_local_or_sqlite_fallback():
    # Normalizes standard Neon postgresql:// URLs to postgresql+psycopg://
    normalized = Settings(
        _env_file=None,
        ENVIRONMENT="development",
        DATABASE_URL="postgresql://neondb_owner:secret@ep-demo.aws.neon.tech/neondb?sslmode=require",
    )
    assert normalized.DATABASE_URL.startswith("postgresql+psycopg://")

    # Missing URL, SQLite, local Postgres, Docker db host, and missing Neon SSL must all fail
    for bad_url in (
        None,
        "",
        "sqlite:///./couponmart.db",
        "postgresql+psycopg://postgres:postgres@localhost:5432/couponmart",
        "postgresql+psycopg://postgres:postgres@db:5432/couponmart",
        "postgresql://neondb_owner:secret@ep-demo.aws.neon.tech/neondb",
    ):
        with pytest.raises(ValueError):
            Settings(
                _env_file=None,
                ENVIRONMENT="development",
                DATABASE_URL=bad_url,
            )


def test_health_endpoint_reports_real_db_and_email_status(client, monkeypatch: pytest.MonkeyPatch):
    healthy = client.get("/health")
    assert healthy.status_code == 200
    payload = healthy.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["auth_configured"] is True
    assert payload["email_provider"]["configured"] is True
    assert payload["google_oauth"]["configured"] is False
    assert payload["payment_provider"]["provider"] == "razorpay"
    assert payload["payment_provider"]["configured"] is False

    from app.core.config import settings

    monkeypatch.setattr(settings, "EMAIL_API_KEY", "your-email-provider-api-key")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_mock_key_id")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "rzp_test_mock_secret_value")
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "whsec_test_mock_value")
    unconfigured = client.get("/health")
    assert unconfigured.status_code == 200
    assert unconfigured.json()["email_provider"]["configured"] is False
    assert unconfigured.json()["google_oauth"]["configured"] is True
    assert unconfigured.json()["payment_provider"]["configured"] is True
    assert unconfigured.json()["payment_provider"]["webhook_configured"] is True


def test_placeholder_detection_flags_template_domains_and_prefixes():
    from app.core.config import is_placeholder_value

    assert is_placeholder_value(None) is True
    assert is_placeholder_value("") is True
    assert is_placeholder_value("your-session-secret") is True
    assert is_placeholder_value("replace-with-at-least-32-char-random-auth-secret") is True
    assert is_placeholder_value("noreply@yourdomain.com") is True
    assert is_placeholder_value("noreply@example.com") is True
    assert is_placeholder_value("onboarding@resend.dev") is False
    assert is_placeholder_value("verify@couponmart.test") is False
