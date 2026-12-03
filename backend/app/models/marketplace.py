from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base
from app.utils.datetime_utils import utcnow


class SellerProfile(Base):
    __tablename__ = "seller_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    display_name = Column(String(100), nullable=False)
    bio = Column(Text, nullable=True)
    seller_status = Column(
        String(32),
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
        index=True,
    )
    is_demo_showcase = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )
    accepted_terms_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    user = relationship("User", back_populates="seller_profile")
    listings = relationship("CouponListing", back_populates="seller_profile")

    __table_args__ = (
        CheckConstraint(
            "seller_status IN ('PENDING_APPROVAL', 'ACTIVE', 'SUSPENDED', 'DISABLED')",
            name="ck_seller_profiles_status_valid",
        ),
    )


class PromotionalBanner(Base):
    __tablename__ = "promotional_banners"

    id = Column(Integer, primary_key=True, index=True)
    banner_type = Column(String(32), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    subtitle = Column(String(300), nullable=True)
    badge_text = Column(String(64), nullable=True)
    cta_label = Column(String(64), nullable=True)
    image_url = Column(String(512), nullable=False)
    mobile_image_url = Column(String(512), nullable=True)
    alt_text = Column(String(255), nullable=False)
    target_url = Column(String(512), nullable=False)
    theme_variant = Column(String(32), nullable=False, default="orange", server_default="orange")
    starts_at = Column(DateTime(timezone=True), nullable=True)
    ends_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    display_priority = Column(Integer, nullable=False, default=100, server_default="100")
    placement = Column(String(64), nullable=False, default="homepage", server_default="homepage")
    created_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "banner_type IN ('HERO', 'SECONDARY', 'CATEGORY', 'DEAL_OF_THE_DAY', "
            "'TRENDING', 'BRAND', 'FESTIVAL', 'NEW_ARRIVALS')",
            name="ck_promotional_banners_type_valid",
        ),
    )


class CouponDefinition(Base):
    __tablename__ = "coupon_definitions"

    id = Column(Integer, primary_key=True, index=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    catalog_product_id = Column(
        Integer,
        ForeignKey("catalog_products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title = Column(String(160), nullable=False)
    coupon_type = Column(String(32), nullable=False)
    face_value = Column(Numeric(10, 2), nullable=True)
    currency = Column(String(8), nullable=False, default="INR", server_default="INR")
    discount_label = Column(String(64), nullable=True)
    standard_terms = Column(Text, nullable=True)
    created_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    brand = relationship("Brand")
    category = relationship("Category")
    catalog_product = relationship("CatalogProduct")
    listings = relationship("CouponListing", back_populates="definition")

    __table_args__ = (
        CheckConstraint(
            "coupon_type IN ('GIFT_CARD', 'DISCOUNT_CODE', "
            "'SUBSCRIPTION_CODE', 'CASHBACK_VOUCHER')",
            name="ck_coupon_definitions_coupon_type_valid",
        ),
    )


class CouponListing(Base):
    __tablename__ = "coupon_listings"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(180), unique=True, index=True, nullable=False)
    seller_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seller_profile_id = Column(
        Integer,
        ForeignKey("seller_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    coupon_definition_id = Column(
        Integer,
        ForeignKey("coupon_definitions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    brand_id = Column(
        Integer,
        ForeignKey("brands.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    catalog_product_id = Column(
        Integer,
        ForeignKey("catalog_products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title = Column(String(160), nullable=False)
    short_description = Column(String(300), nullable=False)
    coupon_type = Column(String(32), nullable=False)
    offer_format = Column(
        String(32),
        nullable=False,
        default="FIXED_VALUE_COUPON",
        server_default="FIXED_VALUE_COUPON",
        index=True,
    )
    face_value = Column(Numeric(10, 2), nullable=True)
    selling_price = Column(Numeric(10, 2), nullable=False)
    min_purchase_amount = Column(Numeric(10, 2), nullable=True)
    discount_badge_text = Column(String(48), nullable=True)
    currency = Column(String(8), nullable=False, default="INR", server_default="INR")
    starts_at = Column(DateTime(timezone=True), nullable=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    terms_and_conditions = Column(Text, nullable=False)
    usage_restrictions = Column(Text, nullable=True)
    redemption_instructions = Column(Text, nullable=True)
    fulfillment_method = Column(
        String(32),
        nullable=False,
        default="ENCRYPTED_CODE_VAULT",
        server_default="ENCRYPTED_CODE_VAULT",
    )
    is_transferable_declared = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    supporting_image_url = Column(String(512), nullable=True)
    listing_status = Column(
        String(32),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
        index=True,
    )
    is_trending = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    is_featured = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    is_sample_showcase = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )
    published_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    seller = relationship("User")
    seller_profile = relationship("SellerProfile", back_populates="listings")
    definition = relationship("CouponDefinition", back_populates="listings")
    brand = relationship("Brand")
    category = relationship("Category")
    catalog_product = relationship("CatalogProduct")
    inventory_items = relationship(
        "CouponInventoryItem",
        back_populates="listing",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("selling_price > 0", name="ck_coupon_listings_price_positive"),
        CheckConstraint(
            "face_value IS NULL OR face_value >= selling_price",
            name="ck_coupon_listings_face_value_gte_price",
        ),
        CheckConstraint(
            "min_purchase_amount IS NULL OR min_purchase_amount >= 0",
            name="ck_coupon_listings_min_purchase_nonneg",
        ),
        CheckConstraint(
            "fulfillment_method IN ('ENCRYPTED_CODE_VAULT', 'PROMO_ENTITLEMENT')",
            name="ck_coupon_listings_fulfillment_valid",
        ),
        CheckConstraint(
            "listing_status IN ('DRAFT', 'PENDING_REVIEW', 'ACTIVE', "
            "'PAUSED', 'SOLD_OUT', 'EXPIRED', 'ARCHIVED')",
            name="ck_coupon_listings_status_valid",
        ),
        CheckConstraint(
            "offer_format IN ('FLAT_DISCOUNT', 'PERCENTAGE_DISCOUNT', 'CASHBACK_OFFER', "
            "'BOGO_OFFER', 'FIXED_VALUE_COUPON', 'CATEGORY_DISCOUNT', 'BRAND_DISCOUNT', "
            "'PRODUCT_OFFER', 'SERVICE_OFFER', 'LIMITED_PERIOD', 'SPECIAL_PROMOTIONAL')",
            name="ck_coupon_listings_offer_format_valid",
        ),
        Index("ix_coupon_listings_status_expires", "listing_status", "expires_at"),
    )


class CouponInventoryItem(Base):
    __tablename__ = "coupon_inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(
        Integer,
        ForeignKey("coupon_listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code_ciphertext = Column(Text, nullable=False)
    code_hash = Column(String(64), nullable=False, index=True)
    code_hint = Column(String(16), nullable=False)
    inventory_mode = Column(
        String(32),
        nullable=False,
        default="REAL",
        server_default="REAL",
        index=True,
    )
    inventory_status = Column(
        String(24),
        nullable=False,
        default="AVAILABLE",
        server_default="AVAILABLE",
        index=True,
    )
    order_item_id = Column(
        Integer,
        ForeignKey("order_items.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reserved_until = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    sold_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    listing = relationship("CouponListing", back_populates="inventory_items")

    __table_args__ = (
        CheckConstraint(
            "inventory_mode IN ('INTERNAL_ENTITLEMENT', 'REAL')",
            name="ck_coupon_inventory_mode_valid",
        ),
        CheckConstraint(
            "inventory_status IN ('AVAILABLE', 'RESERVED', 'SOLD', 'VOIDED', 'EXPIRED')",
            name="ck_coupon_inventory_status_valid",
        ),
        UniqueConstraint("listing_id", "code_hash", name="uq_coupon_inventory_listing_code_hash"),
        Index("ix_coupon_inventory_listing_status", "listing_id", "inventory_status"),
        Index(
            "ix_coupon_inventory_listing_mode_status",
            "listing_id",
            "inventory_mode",
            "inventory_status",
        ),
        Index(
            "ix_coupon_inventory_status_mode_listing",
            "inventory_status",
            "inventory_mode",
            "listing_id",
            "expires_at",
        ),
    )


class PromoEntitlement(Base):
    """CouponMart-issued promotional entitlement fulfilled only after verified payment."""

    __tablename__ = "promo_entitlements"

    id = Column(Integer, primary_key=True, index=True)
    entitlement_code_ciphertext = Column(Text, nullable=False)
    entitlement_code_hash = Column(String(64), nullable=False, unique=True)
    code_hint = Column(String(16), nullable=False)
    listing_id = Column(
        Integer,
        ForeignKey("coupon_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_item_id = Column(
        Integer,
        ForeignKey("order_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    inventory_item_id = Column(
        Integer,
        ForeignKey("coupon_inventory_items.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    buyer_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    brand_id = Column(
        Integer,
        ForeignKey("brands.id", ondelete="RESTRICT"),
        nullable=False,
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title_snapshot = Column(String(160), nullable=False)
    benefit_summary = Column(String(255), nullable=False)
    min_purchase_amount = Column(Numeric(10, 2), nullable=True)
    entitlement_status = Column(
        String(24),
        nullable=False,
        default="ISSUED",
        server_default="ISSUED",
        index=True,
    )
    expires_at = Column(DateTime(timezone=True), nullable=False)
    issued_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    redeemed_at = Column(DateTime(timezone=True), nullable=True)
    redemption_receipt_code = Column(String(32), nullable=True, unique=True)
    redemption_order_reference = Column(String(64), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )

    listing = relationship("CouponListing")
    order = relationship("Order")
    buyer = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "entitlement_status IN ('ISSUED', 'REDEEMED', 'EXPIRED', 'CANCELLED')",
            name="ck_promo_entitlements_status_valid",
        ),
    )


class WishlistItem(Base):
    __tablename__ = "wishlist_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    listing_id = Column(
        Integer,
        ForeignKey("coupon_listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )

    listing = relationship("CouponListing")

    __table_args__ = (UniqueConstraint("user_id", "listing_id", name="uq_wishlist_user_listing"),)


class UserNotification(Base):
    __tablename__ = "user_notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notification_type = Column(String(64), nullable=False)
    title = Column(String(160), nullable=False)
    body = Column(Text, nullable=False)
    link_url = Column(String(512), nullable=True)
    is_read = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
        index=True,
    )
