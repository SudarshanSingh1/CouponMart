from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.commerce import OrderOut


class PaymentConfigOut(BaseModel):
    provider: str
    configured: bool
    webhook_configured: bool
    currency: str
    key_id: Optional[str] = None
    reservation_timeout_minutes: int


class RazorpayCreateOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: str = Field(..., min_length=8, max_length=64)
    order_id: Optional[int] = Field(default=None, ge=1)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("idempotency_key")
    @classmethod
    def clean_key(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 8:
            raise ValueError("Idempotency key must be at least 8 characters.")
        return cleaned


class RazorpayCheckoutOrderOut(BaseModel):
    order: OrderOut
    razorpay_key_id: str
    razorpay_order_id: str
    amount: Decimal
    amount_subunits: int
    currency: str
    receipt: str
    prefill_name: str
    prefill_email: str
    description: str


class RazorpayVerifyPaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int = Field(..., ge=1)
    razorpay_order_id: str = Field(..., min_length=8, max_length=128)
    razorpay_payment_id: str = Field(..., min_length=8, max_length=128)
    razorpay_signature: str = Field(..., min_length=32, max_length=256)

    @field_validator("razorpay_order_id", "razorpay_payment_id", "razorpay_signature")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class RazorpayFailureRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int = Field(..., ge=1)
    razorpay_order_id: Optional[str] = Field(default=None, max_length=128)
    razorpay_payment_id: Optional[str] = Field(default=None, max_length=128)
    error_code: Optional[str] = Field(default=None, max_length=64)
    error_description: Optional[str] = Field(default=None, max_length=255)
    cancelled_by_user: bool = False


class WebhookAckOut(BaseModel):
    status: str
    event_type: str
