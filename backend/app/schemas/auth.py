import re
from datetime import datetime
from typing import Optional

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.core.security import normalize_email

_PASSWORD_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")
_OTP_RE = re.compile(r"^\d{6}$")


def _validate_full_name(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2:
        raise ValueError("Full name must be at least 2 characters.")
    if len(cleaned) > 150:
        raise ValueError("Full name must not exceed 150 characters.")
    return cleaned


def _validate_strong_password(password: str) -> str:
    if not password or not password.strip():
        raise ValueError("Password is required.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password) > 128:
        raise ValueError("Password must not exceed 128 characters.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one digit.")
    if not _PASSWORD_SPECIAL_RE.search(password):
        raise ValueError("Password must include at least one special character.")
    return password


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        ...,
        validation_alias=AliasChoices("full_name", "fullName"),
        min_length=1,
        max_length=150,
    )
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(
        ...,
        validation_alias=AliasChoices("confirm_password", "confirmPassword"),
        min_length=1,
        max_length=128,
    )

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, v: str) -> str:
        return _validate_full_name(v)

    @field_validator("email", mode="before")
    @classmethod
    def check_email(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_email(v)
        return v

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        return _validate_strong_password(v)

    @model_validator(mode="after")
    def check_passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirmation password do not match.")
        return self


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_email(v)
        return v

    @field_validator("code", mode="before")
    @classmethod
    def validate_otp(cls, v: object) -> object:
        if isinstance(v, str):
            cleaned = v.strip()
            if not _OTP_RE.match(cleaned):
                raise ValueError("Verification code must be a 6-digit numeric code.")
            return cleaned
        raise ValueError("Verification code must be a 6-digit numeric code.")


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_email(v)
        return v


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)
    remember_me: bool = Field(
        default=False,
        validation_alias=AliasChoices("remember_me", "rememberMe"),
    )

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_email(v)
        return v


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(
        ...,
        validation_alias=AliasChoices("full_name", "fullName"),
        min_length=1,
        max_length=150,
    )

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, v: str) -> str:
        return _validate_full_name(v)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    is_email_verified: bool
    email_verified_at: Optional[datetime] = None
    account_status: str
    roles: list[str]
    permissions: list[str]
    dashboard_route: str
    created_at: datetime
    last_login_at: Optional[datetime] = None


class RegisterResponse(BaseModel):
    message: str
    email_masked: str
    requires_email_verification: bool = True
    otp_expires_in_seconds: int
    resend_cooldown_seconds: int


class VerifyEmailResponse(BaseModel):
    message: str
    verified: bool = True
    redirect_to: str = "/login"


class ResendVerificationResponse(BaseModel):
    message: str
    resend_cooldown_seconds: int


class AuthResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class MessageResponse(BaseModel):
    message: str


class DashboardPanelResponse(BaseModel):
    panel: str
    authorized: bool
    message: str
    user: UserOut


class AuthProvidersResponse(BaseModel):
    google_oauth_enabled: bool
