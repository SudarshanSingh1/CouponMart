from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.marketplace import BrandSummaryOut, CategorySummaryOut


class CartItemAddRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    listing_id: int = Field(..., ge=1)
    quantity: int = Field(default=1, ge=1, le=10)


class CartItemUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(..., ge=1, le=10)


class CartItemOut(BaseModel):
    id: int
    listing_id: int
    listing_slug: str
    title: str
    coupon_type: str
    face_value: Optional[Decimal] = None
    unit_price: Decimal
    line_total: Decimal
    currency: str
    quantity: int
    available_quantity: int
    availability_status: str
    price_changed: bool = False
    brand: BrandSummaryOut
    category: CategorySummaryOut
    seller_display_name: str
    expires_at: datetime


class CartOut(BaseModel):
    id: Optional[str] = None
    cart_scope: str
    item_count: int
    total_quantity: int
    subtotal_amount: Decimal
    currency: str = "INR"
    items: list[CartItemOut] = Field(default_factory=list)
    notices: list[str] = Field(default_factory=list)


class CartMergeResponse(BaseModel):
    cart: CartOut
    merged_items_count: int
    warnings: list[str] = Field(default_factory=list)


class PaymentRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    provider: str
    provider_order_id: Optional[str] = None
    provider_payment_id: Optional[str] = None
    provider_signature_verified: bool = False
    payment_status: str
    amount: Decimal
    amount_subunits: int
    currency: str
    status_reason: Optional[str] = None
    failure_code: Optional[str] = None
    failure_description: Optional[str] = None
    verified_at: Optional[datetime] = None
    captured_at: Optional[datetime] = None
    created_at: datetime


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    listing_id: int
    listing_title_snapshot: str
    brand_name_snapshot: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    listing_slug: Optional[str] = None


class OrderOut(BaseModel):
    id: int
    order_number: str
    order_status: str
    currency: str
    subtotal_amount: Decimal
    platform_fee_amount: Decimal
    total_amount: Decimal
    notes: Optional[str] = None
    reservation_expires_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    celebration_seen_at: Optional[datetime] = None
    celebration_completed_at: Optional[datetime] = None
    celebration_eligible: bool = False
    created_at: datetime
    items: list[OrderItemOut]
    payment_records: list[PaymentRecordOut]


class CelebrationAckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase: Literal["started", "completed"] = "started"


class PromoEntitlementOut(BaseModel):
    id: int
    listing_id: int
    title: str
    benefit_summary: str
    code_hint: str
    entitlement_code: Optional[str] = None
    entitlement_status: Literal["ISSUED", "REDEEMED", "EXPIRED", "CANCELLED"]
    min_purchase_amount: Optional[Decimal] = None
    expires_at: datetime
    issued_at: datetime
    redeemed_at: Optional[datetime] = None
    redemption_receipt_code: Optional[str] = None
    redemption_order_reference: Optional[str] = None


class RedeemEntitlementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purchase_amount: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    reference: Optional[str] = Field(default=None, max_length=64)


class BuyerCouponEntryOut(BaseModel):
    order_id: int
    order_number: str
    order_status: str
    payment_status: str
    fulfillment_method: Literal["ENCRYPTED_CODE_VAULT", "PROMO_ENTITLEMENT"] = (
        "ENCRYPTED_CODE_VAULT"
    )
    listing_title: str
    brand_name: str
    offer_format: Optional[str] = None
    min_purchase_amount: Optional[Decimal] = None
    expires_at: Optional[datetime] = None
    redemption_instructions: Optional[str] = None
    quantity: int
    unit_price: Decimal
    code_release_status: str
    revealed_codes: list[str] = Field(default_factory=list)
    entitlements: list[PromoEntitlementOut] = Field(default_factory=list)
    created_at: datetime
