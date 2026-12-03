import json
from typing import Literal, Optional
from urllib.parse import parse_qs, urlsplit

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_PREFIXES = ("your-", "replace-with", "changeme", "example-")
_PLACEHOLDER_DOMAINS = ("yourdomain.com", "example.com", "example.org", "example.net")
_DISALLOWED_LOCAL_DB_HOSTS = frozenset(
    {"localhost", "127.0.0.1", "::1", "0.0.0.0", "db", "postgres", "host.docker.internal"}
)
_ALLOWED_NEON_SSL_MODES = frozenset({"require", "verify-ca", "verify-full"})


def is_placeholder_value(value: Optional[str]) -> bool:
    if not value:
        return True
    cleaned = value.strip().lower()
    if not cleaned:
        return True
    if any(cleaned.startswith(prefix) for prefix in _PLACEHOLDER_PREFIXES):
        return True
    if "@" in cleaned:
        domain = cleaned.split("@", 1)[1]
        if any(domain == d or domain.endswith(f".{d}") for d in _PLACEHOLDER_DOMAINS):
            return True
    return False


def normalize_postgresql_url(raw_url: str) -> str:
    cleaned = raw_url.strip().strip('"').strip("'")
    if cleaned.startswith("postgres://"):
        return f"postgresql+psycopg://{cleaned[len('postgres://') :]}"
    if cleaned.startswith("postgresql://"):
        return f"postgresql+psycopg://{cleaned[len('postgresql://') :]}"
    return cleaned


class Settings(BaseSettings):
    PROJECT_NAME: str = "CouponMart"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: Literal["development", "staging", "production", "test"] = "development"

    # Database (Neon PostgreSQL only; no silent local Postgres or SQLite fallback)
    DATABASE_URL: Optional[str] = None

    # URLs & CORS
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: list[str] | str = ["http://localhost:3000", "http://127.0.0.1:3000"]
    BACKEND_CORS_ORIGINS: Optional[list[str] | str] = None

    # Authentication & Token Signing
    AUTH_SECRET: Optional[str] = None
    SESSION_SECRET: Optional[str] = None
    ENCRYPTION_KEY: Optional[str] = None
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "couponmart-api"
    JWT_AUDIENCE: str = "couponmart-web"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REMEMBER_ME_REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Refresh Cookie Policy
    REFRESH_COOKIE_NAME: str = "couponmart_refresh_token"
    COOKIE_SECURE: Optional[bool] = None
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_DOMAIN: Optional[str] = None

    # Email Verification OTP
    OTP_LENGTH: int = 6
    OTP_EXPIRY_MINUTES: int = 10
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    OTP_MAX_ATTEMPTS: int = 5

    # Email Provider
    EMAIL_PROVIDER: Literal["resend", "brevo", "smtp"] = "resend"
    EMAIL_API_KEY: Optional[str] = None
    EMAIL_FROM_ADDRESS: Optional[str] = None
    EMAIL_FROM_NAME: str = "CouponMart"
    EMAIL_TIMEOUT_SECONDS: float = 10.0

    # Optional SMTP transport settings when EMAIL_PROVIDER="smtp"
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True

    # Rate Limiting (PostgreSQL-backed by default; optional Redis URL)
    RATE_LIMIT_ENABLED: bool = True
    REDIS_URL: Optional[str] = None
    RATE_LIMIT_REGISTER_IP_MAX: int = 10
    RATE_LIMIT_REGISTER_IP_WINDOW_SECONDS: int = 900
    RATE_LIMIT_REGISTER_EMAIL_MAX: int = 3
    RATE_LIMIT_REGISTER_EMAIL_WINDOW_SECONDS: int = 900
    RATE_LIMIT_LOGIN_IP_MAX: int = 20
    RATE_LIMIT_LOGIN_IP_WINDOW_SECONDS: int = 900
    RATE_LIMIT_LOGIN_ACCOUNT_MAX: int = 5
    RATE_LIMIT_LOGIN_ACCOUNT_WINDOW_SECONDS: int = 900
    RATE_LIMIT_VERIFY_IP_MAX: int = 15
    RATE_LIMIT_VERIFY_IP_WINDOW_SECONDS: int = 900
    RATE_LIMIT_VERIFY_ACCOUNT_MAX: int = 10
    RATE_LIMIT_VERIFY_ACCOUNT_WINDOW_SECONDS: int = 900
    RATE_LIMIT_RESEND_IP_MAX: int = 10
    RATE_LIMIT_RESEND_IP_WINDOW_SECONDS: int = 3600
    RATE_LIMIT_RESEND_ACCOUNT_MAX: int = 5
    RATE_LIMIT_RESEND_ACCOUNT_WINDOW_SECONDS: int = 3600
    RATE_LIMIT_REFRESH_IP_MAX: int = 60
    RATE_LIMIT_REFRESH_IP_WINDOW_SECONDS: int = 900

    # Google OAuth 2.0 / OpenID Connect
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: Optional[str] = None
    GOOGLE_DISCOVERY_URL: str = "https://accounts.google.com/.well-known/openid-configuration"
    GOOGLE_OAUTH_STATE_COOKIE_NAME: str = "couponmart_google_oauth_state"
    GOOGLE_OAUTH_STATE_TTL_SECONDS: int = 600

    # Marketplace, Cart & Seller Policy
    SELLER_LISTINGS_REQUIRE_ADMIN_APPROVAL: bool = False
    PROMO_ENTITLEMENTS_ENABLED: bool = False
    GUEST_CART_COOKIE_NAME: str = "couponmart_cart_session"
    GUEST_CART_EXPIRE_DAYS: int = 14
    CART_MAX_QUANTITY_PER_ITEM: int = 10

    # Payment Provider (Razorpay)
    PAYMENT_PROVIDER: Literal["razorpay"] = "razorpay"
    RAZORPAY_KEY_ID: Optional[str] = None
    RAZORPAY_KEY_SECRET: Optional[str] = None
    RAZORPAY_WEBHOOK_SECRET: Optional[str] = None
    RAZORPAY_CURRENCY: str = "INR"
    RAZORPAY_WEBHOOK_TOLERANCE_SECONDS: int = 300
    RAZORPAY_MIN_AMOUNT_INR: int = 1
    RAZORPAY_MAX_AMOUNT_INR: int = 100000
    PAYMENT_RESERVATION_TIMEOUT_MINUTES: int = 15

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = str(value).strip()
        if not cleaned:
            return None
        return normalize_postgresql_url(cleaned)

    @field_validator("CORS_ORIGINS", "BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value) -> Optional[list[str]]:
        if value is None:
            return None
        if isinstance(value, list):
            return [str(item).strip().rstrip("/") for item in value if str(item).strip()]
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(item).strip().rstrip("/") for item in parsed if str(item).strip()]
            return [item.strip().rstrip("/") for item in stripped.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def finalize_settings(self):
        if isinstance(self.CORS_ORIGINS, str):
            self.CORS_ORIGINS = self.parse_cors_origins(self.CORS_ORIGINS) or []
        if isinstance(self.BACKEND_CORS_ORIGINS, str):
            self.BACKEND_CORS_ORIGINS = self.parse_cors_origins(self.BACKEND_CORS_ORIGINS)
        if self.BACKEND_CORS_ORIGINS:
            self.CORS_ORIGINS = list(self.BACKEND_CORS_ORIGINS)

        # Ensure FRONTEND_URL is included in CORS origins if explicitly configured
        normalized_frontend = self.FRONTEND_URL.strip().rstrip("/")
        if normalized_frontend and normalized_frontend not in self.CORS_ORIGINS:
            self.CORS_ORIGINS.append(normalized_frontend)

        # Fallback from legacy SESSION_SECRET when AUTH_SECRET is absent
        if is_placeholder_value(self.AUTH_SECRET) and not is_placeholder_value(self.SESSION_SECRET):
            self.AUTH_SECRET = self.SESSION_SECRET

        # Secure cookies automatically in production/staging HTTPS deployments
        if self.COOKIE_SECURE is None:
            self.COOKIE_SECURE = self.ENVIRONMENT in ("production", "staging")

        if self.COOKIE_SAMESITE == "none" and not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SAMESITE='none' requires COOKIE_SECURE=True.")

        if self.ENVIRONMENT != "test":
            self.validate_database_configuration()

        if self.ENVIRONMENT == "production":
            self.validate_production_configuration()

        return self

    @property
    def effective_database_url(self) -> str:
        if not self.DATABASE_URL:
            raise ValueError(
                "DATABASE_URL is not configured. Set a Neon PostgreSQL connection string in .env."
            )
        return normalize_postgresql_url(self.DATABASE_URL)

    def validate_database_configuration(self) -> None:
        raw_url = self.DATABASE_URL
        if not raw_url or is_placeholder_value(raw_url):
            raise ValueError(
                "DATABASE_URL is missing or uses a placeholder value. "
                "Configure a valid Neon PostgreSQL URL."
            )

        normalized = normalize_postgresql_url(raw_url)
        parsed = urlsplit(normalized)
        if parsed.scheme != "postgresql+psycopg":
            raise ValueError(
                "CouponMart requires PostgreSQL with the psycopg driver; "
                "SQLite and other database backends are disabled."
            )

        hostname = (parsed.hostname or "").strip().lower()
        if not hostname or hostname in _DISALLOWED_LOCAL_DB_HOSTS or is_placeholder_value(hostname):
            raise ValueError(
                "Local or placeholder database hostnames are disabled. "
                "DATABASE_URL must target Neon PostgreSQL."
            )

        ssl_modes = {m.strip().lower() for m in parse_qs(parsed.query).get("sslmode", [])}
        if (
            hostname.endswith(".neon.tech") or self.ENVIRONMENT in ("production", "staging")
        ) and not (ssl_modes & _ALLOWED_NEON_SSL_MODES):
            raise ValueError(
                "Neon PostgreSQL DATABASE_URL must enforce TLS via sslmode=require "
                "(or verify-ca / verify-full)."
            )

    @property
    def effective_auth_secret(self) -> Optional[str]:
        if is_placeholder_value(self.AUTH_SECRET):
            return None
        return self.AUTH_SECRET

    def is_auth_secret_valid(self) -> bool:
        secret = self.effective_auth_secret
        return bool(secret and len(secret) >= 32)

    def is_email_configured(self) -> bool:
        if is_placeholder_value(self.EMAIL_FROM_ADDRESS):
            return False
        if self.EMAIL_PROVIDER in ("resend", "brevo"):
            return not is_placeholder_value(self.EMAIL_API_KEY)
        if self.EMAIL_PROVIDER == "smtp":
            return not is_placeholder_value(self.SMTP_HOST)
        return False

    def is_razorpay_configured(self) -> bool:
        return (
            self.PAYMENT_PROVIDER == "razorpay"
            and not is_placeholder_value(self.RAZORPAY_KEY_ID)
            and not is_placeholder_value(self.RAZORPAY_KEY_SECRET)
        )

    def is_razorpay_webhook_configured(self) -> bool:
        return self.PAYMENT_PROVIDER == "razorpay" and not is_placeholder_value(
            self.RAZORPAY_WEBHOOK_SECRET
        )

    def is_promo_entitlements_enabled(self) -> bool:
        """Allow internal promotional entitlements strictly outside production when enabled."""
        if self.ENVIRONMENT == "production":
            return False
        return bool(self.PROMO_ENTITLEMENTS_ENABLED)

    @property
    def effective_google_redirect_uri(self) -> str:
        if self.GOOGLE_REDIRECT_URI and not is_placeholder_value(self.GOOGLE_REDIRECT_URI):
            return self.GOOGLE_REDIRECT_URI.strip()
        return f"{self.BACKEND_URL.rstrip('/')}{self.API_V1_STR}/auth/google/callback"

    def is_google_oauth_configured(self) -> bool:
        return (
            not is_placeholder_value(self.GOOGLE_CLIENT_ID)
            and not is_placeholder_value(self.GOOGLE_CLIENT_SECRET)
            and bool(self.effective_google_redirect_uri)
        )

    def validate_production_configuration(self) -> None:
        if self.PROMO_ENTITLEMENTS_ENABLED:
            raise ValueError("PROMO_ENTITLEMENTS_ENABLED must be False in production.")
        if not self.is_auth_secret_valid():
            raise ValueError(
                "AUTH_SECRET must be set to a strong non-placeholder secret "
                "(>= 32 chars) in production."
            )
        if "*" in self.CORS_ORIGINS:
            raise ValueError("Wildcard '*' CORS origin is forbidden in production.")
        if "localhost" in self.FRONTEND_URL or "127.0.0.1" in self.FRONTEND_URL:
            raise ValueError("FRONTEND_URL cannot point to localhost in production.")
        if not self.COOKIE_SECURE:
            raise ValueError("COOKIE_SECURE must be True in production.")
        has_client_id = not is_placeholder_value(self.GOOGLE_CLIENT_ID)
        has_client_secret = not is_placeholder_value(self.GOOGLE_CLIENT_SECRET)
        if has_client_id != has_client_secret:
            raise ValueError("Both GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set together.")
        if self.is_google_oauth_configured():
            redirect_uri = self.effective_google_redirect_uri
            if (
                not redirect_uri.startswith("https://")
                or "localhost" in redirect_uri
                or "127.0.0.1" in redirect_uri
            ):
                raise ValueError(
                    "GOOGLE_REDIRECT_URI must be a non-localhost HTTPS URL in production."
                )


settings = Settings()
