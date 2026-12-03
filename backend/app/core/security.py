import base64
import hashlib
import hmac
import secrets
from datetime import timedelta
from typing import Any
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken
from joserfc import errors as jose_errors
from joserfc import jwt
from joserfc.jwk import OctKey

from app.core.config import is_placeholder_value, settings
from app.core.exceptions import APIException, AuthConfigurationError
from app.utils.datetime_utils import utcnow

_password_hasher = PasswordHasher()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def mask_email(email: str) -> str:
    normalized = normalize_email(email)
    if "@" not in normalized:
        return "***"
    local, domain = normalized.split("@", 1)
    if len(local) <= 1:
        masked_local = "*"
    elif len(local) == 2:
        masked_local = f"{local[0]}*"
    else:
        masked_local = f"{local[:2]}{'*' * min(len(local) - 2, 5)}"
    return f"{masked_local}@{domain}"


def _require_auth_secret() -> str:
    secret = settings.effective_auth_secret
    if not secret or len(secret) < 32:
        raise AuthConfigurationError(
            "Authentication signing secret is missing or too short (minimum 32 characters)."
        )
    return secret


def get_password_hash(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password or hashed_password == "!":
        return False
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def needs_password_rehash(hashed_password: str) -> bool:
    try:
        return _password_hasher.check_needs_rehash(hashed_password)
    except InvalidHashError:
        return True


def generate_numeric_otp(length: int = 6) -> str:
    upper_bound = 10**length
    return f"{secrets.randbelow(upper_bound):0{length}d}"


def generate_otp_salt() -> str:
    return secrets.token_hex(16)


def hash_otp(code: str, salt: str, user_id: int, purpose: str) -> str:
    secret = _require_auth_secret().encode("utf-8")
    payload = f"{salt}:{user_id}:{purpose}:{code}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def verify_otp_hash(
    code: str,
    salt: str,
    user_id: int,
    purpose: str,
    expected_hash: str,
) -> bool:
    computed = hash_otp(code, salt, user_id, purpose)
    return hmac.compare_digest(computed, expected_hash)


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    secret = _require_auth_secret().encode("utf-8")
    payload = f"refresh:{raw_token}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def hash_identifier(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:32]


def generate_guest_cart_token() -> str:
    return secrets.token_urlsafe(32)


def hash_guest_cart_token(raw_token: str) -> str:
    secret = _require_auth_secret().encode("utf-8")
    payload = f"guest_cart:{raw_token}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def _get_coupon_fernet() -> Fernet:
    raw_enc = settings.ENCRYPTION_KEY
    if not is_placeholder_value(raw_enc) and raw_enc:
        candidate = raw_enc.encode("utf-8")
        try:
            return Fernet(candidate)
        except ValueError:
            derived = base64.urlsafe_b64encode(hashlib.sha256(candidate).digest())
            return Fernet(derived)
    secret = _require_auth_secret().encode("utf-8")
    derived = base64.urlsafe_b64encode(
        hashlib.sha256(b"couponmart:inventory:v1:" + secret).digest()
    )
    return Fernet(derived)


def encrypt_coupon_code(raw_code: str) -> str:
    cleaned = raw_code.strip()
    if not cleaned:
        raise ValueError("Coupon code cannot be empty.")
    return _get_coupon_fernet().encrypt(cleaned.encode("utf-8")).decode("utf-8")


def decrypt_coupon_code(ciphertext: str) -> str:
    try:
        return _get_coupon_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise APIException(
            message="Stored coupon inventory credential could not be decrypted.",
            status_code=500,
            error_code="INVENTORY_DECRYPTION_ERROR",
        ) from exc


def hash_coupon_code(raw_code: str) -> str:
    secret = _require_auth_secret().encode("utf-8")
    normalized = raw_code.strip().upper().encode("utf-8")
    return hmac.new(secret, b"coupon_code:" + normalized, hashlib.sha256).hexdigest()


def mask_coupon_code_hint(raw_code: str) -> str:
    cleaned = raw_code.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"****{cleaned[-4:]}"


def create_access_token(
    user_id: int,
    session_id: str,
    roles: list[str],
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    secret = _require_auth_secret()
    now = utcnow()
    ttl = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expires_at = now + ttl
    ttl_seconds = max(1, int(ttl.total_seconds()))

    key = OctKey.import_key(secret)
    header = {"alg": settings.JWT_ALGORITHM, "typ": "JWT"}
    claims = {
        "sub": str(user_id),
        "sid": session_id,
        "roles": roles,
        "type": "access",
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": str(uuid4()),
    }
    token = jwt.encode(header, claims, key)
    return token, ttl_seconds


def decode_access_token(token: str) -> dict[str, Any]:
    if not token or len(token) > 4096:
        raise APIException(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        )

    secret = _require_auth_secret()
    key = OctKey.import_key(secret)

    try:
        decoded = jwt.decode(token, key, algorithms=[settings.JWT_ALGORITHM])
        claims_registry = jwt.JWTClaimsRegistry(
            iss={"essential": True, "value": settings.JWT_ISSUER},
            aud={"essential": True, "value": settings.JWT_AUDIENCE},
            exp={"essential": True},
            sub={"essential": True},
        )
        claims_registry.validate(decoded.claims)
    except jose_errors.ExpiredTokenError as exc:
        raise APIException(
            message="Authentication token has expired.",
            status_code=401,
            error_code="TOKEN_EXPIRED",
        ) from exc
    except jose_errors.JoseError as exc:
        raise APIException(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        ) from exc

    claims = dict(decoded.claims)
    if claims.get("type") != "access" or not claims.get("sid"):
        raise APIException(
            message="Invalid authentication token.",
            status_code=401,
            error_code="INVALID_TOKEN",
        )
    return claims
