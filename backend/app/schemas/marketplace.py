from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


def validate_safe_url_or_path(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned.startswith("/") and not cleaned.startswith("//"):
        return cleaned
    if cleaned.startswith("https://") or cleaned.startswith("http://"):
        return cleaned
    raise ValueError("URL must be an internal path starting with '/' or an HTTP/HTTPS URL.")


class CategorySummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: Optional[str] = None
    icon_key: Optional[str] = None
    image_url: Optional[str] = None
    parent_id: Optional[int] = None
    display_order: int


class CategoryTreeOut(CategorySummaryOut):
    children: list[CategorySummaryOut] = Field(default_factory=list)


class BrandSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: Optional[str] = None
    logo_url: Optional[str] = None
    accent_color: Optional[str] = None
    primary_category_id: Optional[int] = None
    is_featured: bool
    display_order: int


class CatalogProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand_id: int
    category_id: int
    name: str
    slug: str
    description: Optional[str] = None
    coupon_type: str


class BannerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    banner_type: str
    title: str
    subtitle: Optional[str] = None
    badge_text: Optional[str] = None
    cta_label: Optional[str] = None
    image_url: str
    mobile_image_url: Optional[str] = None
    alt_text: str
    target_url: str
    theme_variant: str
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    display_priority: int
    placement: str


OfferFormatType = Literal[
    "FLAT_DISCOUNT",
    "PERCENTAGE_DISCOUNT",
    "CASHBACK_OFFER",
    "BOGO_OFFER",
    "FIXED_VALUE_COUPON",
    "CATEGORY_DISCOUNT",
    "BRAND_DISCOUNT",
    "PRODUCT_OFFER",
    "SERVICE_OFFER",
    "LIMITED_PERIOD",
    "SPECIAL_PROMOTIONAL",
]


class ListingCardOut(BaseModel):
    id: int
    slug: str
    title: str
    short_description: str
    coupon_type: str
    offer_format: str = "FIXED_VALUE_COUPON"
    face_value: Optional[Decimal] = None
    selling_price: Decimal
    min_purchase_amount: Optional[Decimal] = None
    currency: str
    discount_percent: Optional[int] = None
    discount_label: Optional[str] = None
    starts_at: Optional[datetime] = None
    expires_at: datetime
    available_quantity: int
    is_trending: bool
    is_featured: bool
    is_purchasable: bool = False
    brand: BrandSummaryOut
    category: CategorySummaryOut
    seller_display_name: str
    is_wishlisted: bool = False


class ListingDetailOut(ListingCardOut):
    terms_and_conditions: str
    usage_restrictions: Optional[str] = None
    is_transferable_declared: bool
    listing_status: str
    supporting_image_url: Optional[str] = None
    product: Optional[CatalogProductOut] = None
    related_listings: list[ListingCardOut] = Field(default_factory=list)


class ListingSearchResponse(BaseModel):
    items: list[ListingCardOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CategoryDetailOut(BaseModel):
    category: CategoryTreeOut
    breadcrumbs: list[CategorySummaryOut]
    subcategories: list[CategorySummaryOut]
    brands: list[BrandSummaryOut]
    listings: ListingSearchResponse


class BrandDetailOut(BaseModel):
    brand: BrandSummaryOut
    primary_category: Optional[CategorySummaryOut] = None
    products: list[CatalogProductOut]
    listings: ListingSearchResponse


class SearchSuggestionOut(BaseModel):
    kind: Literal["brand", "category", "product", "listing"]
    label: str
    subtitle: Optional[str] = None
    href: str


class HomepageResponse(BaseModel):
    hero_banners: list[BannerOut]
    secondary_banners: list[BannerOut]
    new_arrivals_banner: Optional[BannerOut] = None
    deal_of_the_day_banner: Optional[BannerOut] = None
    recent_trends_banner: Optional[BannerOut] = None
    departments: list[CategoryTreeOut]
    trending_offers: list[ListingCardOut]
    new_arrivals: list[ListingCardOut] = Field(default_factory=list)
    deal_of_the_day: list[ListingCardOut] = Field(default_factory=list)
    featured_brands: list[BrandSummaryOut]
    recent_deals: list[ListingCardOut]


class WishlistItemOut(BaseModel):
    id: int
    listing: ListingCardOut
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    notification_type: str
    title: str
    body: str
    link_url: Optional[str] = None
    is_read: bool
    created_at: datetime


class NotificationsListResponse(BaseModel):
    items: list[NotificationOut]
    unread_count: int
