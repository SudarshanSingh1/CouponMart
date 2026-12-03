from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.auth import UserOut
from app.schemas.marketplace import (
    BrandSummaryOut,
    CategorySummaryOut,
    OfferFormatType,
    validate_safe_url_or_path,
)
from app.utils.datetime_utils import ensure_utc, utcnow

_COUPON_TYPES = ("GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER")


class SellerActivateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(..., min_length=2, max_length=100)
    bio: Optional[str] = Field(default=None, max_length=500)
    accepted_seller_terms: bool

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Seller display name must be at least 2 characters.")
        return cleaned

    @field_validator("bio")
    @classmethod
    def clean_bio(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("accepted_seller_terms")
    @classmethod
    def require_terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError(
                "You must accept the CouponMart seller guidelines to activate selling."
            )
        return v


class SellerProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    bio: Optional[str] = Field(default=None, max_length=500)

    @field_validator("display_name")
    @classmethod
    def clean_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Seller display name must be at least 2 characters.")
        return cleaned


class SellerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    display_name: str
    bio: Optional[str] = None
    seller_status: str
    accepted_terms_at: datetime
    created_at: datetime


class SellerActivateResponse(BaseModel):
    message: str
    seller_profile: SellerProfileOut
    user: UserOut
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class SellerCreateListingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: int = Field(..., ge=1)
    brand_id: int = Field(..., ge=1)
    catalog_product_id: Optional[int] = Field(default=None, ge=1)
    title: str = Field(..., min_length=4, max_length=160)
    short_description: str = Field(..., min_length=10, max_length=300)
    coupon_type: Literal["GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER"]
    offer_format: Optional[OfferFormatType] = None
    face_value: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    selling_price: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    min_purchase_amount: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    discount_badge_text: Optional[str] = Field(default=None, max_length=48)
    starts_at: Optional[datetime] = None
    expires_at: datetime
    terms_and_conditions: str = Field(..., min_length=10, max_length=2000)
    usage_restrictions: Optional[str] = Field(default=None, max_length=1000)
    redemption_instructions: Optional[str] = Field(default=None, max_length=2000)
    fulfillment_method: Literal["ENCRYPTED_CODE_VAULT", "PROMO_ENTITLEMENT"] = (
        "ENCRYPTED_CODE_VAULT"
    )
    is_transferable_declared: bool
    supporting_image_url: Optional[str] = Field(default=None, max_length=512)
    coupon_codes: list[str] = Field(..., min_length=1, max_length=500)
    publish_immediately: bool = True

    @field_validator("title", "short_description", "terms_and_conditions")
    @classmethod
    def clean_required_text(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if not cleaned:
            raise ValueError("Required field cannot be blank.")
        return cleaned

    @field_validator("usage_restrictions", "redemption_instructions", "discount_badge_text")
    @classmethod
    def clean_optional_text(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("supporting_image_url")
    @classmethod
    def check_image_url(cls, v: Optional[str]) -> Optional[str]:
        return validate_safe_url_or_path(v)

    @field_validator("is_transferable_declared")
    @classmethod
    def check_transferable(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Transferability and ownership eligibility must be confirmed.")
        return v

    @field_validator("starts_at")
    @classmethod
    def normalize_starts_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return ensure_utc(v) if v is not None else None

    @field_validator("expires_at")
    @classmethod
    def check_future_expiry(cls, v: datetime) -> datetime:
        dt = ensure_utc(v)
        if dt <= utcnow():
            raise ValueError("Coupon expiry date must be in the future.")
        return dt

    @field_validator("coupon_codes")
    @classmethod
    def validate_codes(cls, codes: list[str]) -> list[str]:
        cleaned_codes = [c.strip() for c in codes if c and c.strip()]
        if not cleaned_codes:
            raise ValueError("Provide at least one valid coupon code.")
        if any(len(c) < 4 or len(c) > 120 for c in cleaned_codes):
            raise ValueError("Each coupon code must be between 4 and 120 characters.")
        normalized = [c.upper() for c in cleaned_codes]
        if len(set(normalized)) != len(normalized):
            raise ValueError("Duplicate coupon codes within the same listing are not allowed.")
        return cleaned_codes

    @model_validator(mode="after")
    def validate_pricing(self) -> "SellerCreateListingRequest":
        if self.face_value is not None and self.face_value < self.selling_price:
            raise ValueError("Selling price cannot exceed the coupon face value.")
        if self.starts_at is not None and self.starts_at >= self.expires_at:
            raise ValueError("Start date must be strictly earlier than expiry date.")
        return self


class SellerUpdateListingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: Optional[int] = Field(default=None, ge=1)
    brand_id: Optional[int] = Field(default=None, ge=1)
    catalog_product_id: Optional[int] = Field(default=None, ge=1)
    title: Optional[str] = Field(default=None, min_length=4, max_length=160)
    short_description: Optional[str] = Field(default=None, min_length=10, max_length=300)
    coupon_type: Optional[
        Literal["GIFT_CARD", "DISCOUNT_CODE", "SUBSCRIPTION_CODE", "CASHBACK_VOUCHER"]
    ] = None
    offer_format: Optional[OfferFormatType] = None
    face_value: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    selling_price: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    min_purchase_amount: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    discount_badge_text: Optional[str] = Field(default=None, max_length=48)
    starts_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    terms_and_conditions: Optional[str] = Field(default=None, min_length=10, max_length=2000)
    usage_restrictions: Optional[str] = Field(default=None, max_length=1000)
    redemption_instructions: Optional[str] = Field(default=None, max_length=2000)
    fulfillment_method: Optional[Literal["ENCRYPTED_CODE_VAULT", "PROMO_ENTITLEMENT"]] = None
    is_transferable_declared: Optional[bool] = None
    listing_status: Optional[Literal["DRAFT", "ACTIVE", "PAUSED", "ARCHIVED"]] = None

    @field_validator("starts_at")
    @classmethod
    def normalize_starts_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        return ensure_utc(v) if v is not None else None

    @field_validator("expires_at")
    @classmethod
    def normalize_expires_at(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is None:
            return None
        dt = ensure_utc(v)
        if dt <= utcnow():
            raise ValueError("Coupon expiry date must be in the future.")
        return dt

    @model_validator(mode="after")
    def validate_schedule_and_price(self) -> "SellerUpdateListingRequest":
        if (
            self.face_value is not None
            and self.selling_price is not None
            and self.face_value < self.selling_price
        ):
            raise ValueError("Selling price cannot exceed the coupon face value.")
        if self.starts_at is not None and self.expires_at is not None:
            if self.starts_at >= self.expires_at:
                raise ValueError("Start date must be strictly earlier than expiry date.")
        return self


class SellerConvertListingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_transferable_declared: bool
    redemption_instructions: Optional[str] = Field(default=None, max_length=2000)
    min_purchase_amount: Optional[Decimal] = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    publish_immediately: bool = True

    @field_validator("is_transferable_declared")
    @classmethod
    def require_transferable(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Seller must explicitly confirm coupon ownership and transferability.")
        return v


class SellerListingOut(BaseModel):
    id: int
    slug: str
    title: str
    short_description: str
    coupon_type: str
    offer_format: str = "FIXED_VALUE_COUPON"
    is_sample_showcase: bool = False
    inventory_mode: Literal["INTERNAL_ENTITLEMENT", "REAL"] = "REAL"
    eligible_for_conversion: bool = False
    face_value: Optional[Decimal] = None
    selling_price: Decimal
    min_purchase_amount: Optional[Decimal] = None
    discount_badge_text: Optional[str] = None
    currency: str
    starts_at: Optional[datetime] = None
    expires_at: datetime
    terms_and_conditions: str
    usage_restrictions: Optional[str] = None
    redemption_instructions: Optional[str] = None
    fulfillment_method: str = "ENCRYPTED_CODE_VAULT"
    is_transferable_declared: bool
    listing_status: str
    available_quantity: int
    reserved_quantity: int
    sold_quantity: int
    expired_quantity: int = 0
    internal_available_quantity: int = 0
    internal_reserved_quantity: int = 0
    internal_sold_quantity: int = 0
    internal_expired_quantity: int = 0
    brand: BrandSummaryOut
    category: CategorySummaryOut
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class SellerInventoryUnitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code_hint: str
    inventory_mode: Literal["INTERNAL_ENTITLEMENT", "REAL"] = "REAL"
    inventory_status: str
    effective_status: str = "AVAILABLE"
    order_item_id: Optional[int] = None
    expires_at: Optional[datetime] = None
    created_at: datetime


class SellerCsvPreviewRowOut(BaseModel):
    row_number: int
    code_hint: str
    expires_at: Optional[datetime] = None
    status: Literal["VALID", "INVALID"]
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class SellerCsvPreviewOut(BaseModel):
    listing_id: int
    total_rows: int
    valid_count: int
    invalid_count: int
    duplicate_count: int
    expired_count: int
    missing_code_count: int
    confirm_eligible: bool
    rows: list[SellerCsvPreviewRowOut]


class SellerCsvConfirmOut(BaseModel):
    listing: SellerListingOut
    imported_count: int
    converted_to_purchasable: bool


class SellerOrderLineOut(BaseModel):
    order_id: int
    order_number: str
    order_status: str
    payment_status: str
    listing_id: int
    listing_title: str
    brand_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    created_at: datetime


class SellerDashboardSummaryOut(BaseModel):
    seller_profile: SellerProfileOut
    total_listings: int
    active_listings: int
    draft_listings: int
    pending_listings: int
    paused_listings: int
    sold_out_listings: int
    showcase_listings: int = 0
    total_available_units: int
    total_reserved_units: int
    total_sold_units: int
    total_expired_units: int = 0
    internal_available_units: int = 0
    internal_reserved_units: int = 0
    internal_sold_units: int = 0
    internal_expired_units: int = 0
    total_orders_count: int
    listings_require_admin_approval: bool
