"""add_marketplace_commerce

Revision ID: 7c2f4b8e9a10
Revises: 1a239b2e97f6
Create Date: 2026-12-01 23:55:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7c2f4b8e9a10"
down_revision: Union[str, Sequence[str], None] = "1a239b2e97f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TOP_CATEGORIES = [
    (
        "Electronics & Tech",
        "electronics-tech",
        "Gadgets, mobiles, laptops, audio, and electronics vouchers.",
        "laptop",
        "/couponmart-electronics.png",
        1,
    ),
    (
        "Fashion & Lifestyle",
        "fashion-lifestyle",
        "Apparel, footwear, accessories, and beauty gift cards.",
        "hanger",
        "/couponmart-bag.png",
        2,
    ),
    (
        "Food & Dining",
        "food-dining",
        "Food delivery, dining out, cafes, and meal coupons.",
        "utensils",
        "/category-food-dining.png",
        3,
    ),
    (
        "Travel & Hospitality",
        "travel-hospitality",
        "Flights, hotels, buses, cabs, and holiday vouchers.",
        "plane",
        "/couponmart-travel.png",
        4,
    ),
    (
        "Entertainment & OTT",
        "entertainment-ott",
        "Streaming subscriptions, cinema tickets, and music passes.",
        "clapperboard",
        "/couponmart-hero-banner.png",
        5,
    ),
    (
        "Grocery & Essentials",
        "grocery-essentials",
        "Supermarkets, quick delivery, home essentials, and pantry.",
        "basket",
        "/couponmart-home-living.png",
        6,
    ),
    (
        "Education & Learning",
        "education-learning",
        "Online courses, exam prep, and skill platforms.",
        "graduation",
        None,
        7,
    ),
    (
        "Finance & Services",
        "finance-services",
        "Bill payments, utility perks, and service memberships.",
        "landmark",
        None,
        8,
    ),
    (
        "Gaming & Digital",
        "gaming-digital",
        "PC gaming wallets, console credits, and digital gift codes.",
        "gamepad",
        None,
        9,
    ),
]

_SUBCATEGORIES = [
    (
        "Mobiles & Accessories",
        "mobiles-accessories",
        "Smartphones, chargers, wearables, and mobile gear.",
        "smartphone",
        "/couponmart-electronics.png",
        "electronics-tech",
        1,
    ),
    (
        "Laptops & Audio",
        "laptops-audio",
        "Computers, headphones, monitors, and peripherals.",
        "headphones",
        "/couponmart-electronics.png",
        "electronics-tech",
        2,
    ),
    (
        "Apparel & Footwear",
        "apparel-footwear",
        "Clothing, sneakers, and seasonal wardrobe deals.",
        "shirt",
        "/couponmart-bag.png",
        "fashion-lifestyle",
        1,
    ),
    (
        "Beauty & Personal Care",
        "beauty-personal-care",
        "Skincare, cosmetics, wellness, and grooming vouchers.",
        "sparkles",
        "/couponmart-beauty.png",
        "fashion-lifestyle",
        2,
    ),
    (
        "Food Delivery",
        "food-delivery",
        "Restaurant delivery and cloud kitchen order discounts.",
        "bike",
        "/category-food-dining.png",
        "food-dining",
        1,
    ),
    (
        "Restaurants & Cafes",
        "restaurants-cafes",
        "Dine-in bills, coffee chains, and buffet vouchers.",
        "coffee",
        "/category-food-dining.png",
        "food-dining",
        2,
    ),
    (
        "Flights & Hotels",
        "flights-hotels",
        "Domestic and international airfare and hotel bookings.",
        "luggage",
        "/couponmart-travel.png",
        "travel-hospitality",
        1,
    ),
    (
        "Rides & Transit",
        "rides-transit",
        "City cabs, intercity rides, and commute passes.",
        "car",
        "/couponmart-travel.png",
        "travel-hospitality",
        2,
    ),
    (
        "Streaming Plans",
        "streaming-plans",
        "Video and audio OTT monthly or annual vouchers.",
        "tv",
        None,
        "entertainment-ott",
        1,
    ),
    (
        "Movies & Events",
        "movies-events",
        "Multiplex tickets and live event passes.",
        "ticket",
        None,
        "entertainment-ott",
        2,
    ),
    (
        "Quick Commerce",
        "quick-commerce",
        "10-minute grocery and household essentials.",
        "zap",
        "/couponmart-home-living.png",
        "grocery-essentials",
        1,
    ),
    (
        "Home & Living",
        "home-living",
        "Furniture, kitchenware, and home organization.",
        "home",
        "/couponmart-home-living.png",
        "grocery-essentials",
        2,
    ),
    (
        "Online Courses",
        "online-courses",
        "Technology, design, and professional learning credits.",
        "book",
        None,
        "education-learning",
        1,
    ),
    (
        "Utility & Bill Pay",
        "utility-bill-pay",
        "Recharge, utility, and membership savings.",
        "credit-card",
        None,
        "finance-services",
        1,
    ),
    (
        "PC & Console Top-Ups",
        "pc-console-topups",
        "Digital wallet codes and in-game currency.",
        "gamepad",
        None,
        "gaming-digital",
        1,
    ),
]

_BRANDS = [
    (
        "Amazon",
        "amazon",
        "All-category shopping, electronics, and e-gift vouchers.",
        "/brands/amazon.svg",
        "#FF9900",
        "electronics-tech",
        True,
        1,
    ),
    (
        "Flipkart",
        "flipkart",
        "Electronics, mobiles, appliances, and marketplace e-vouchers.",
        "/brands/flipkart.svg",
        "#2874F0",
        "electronics-tech",
        True,
        2,
    ),
    (
        "Myntra",
        "myntra",
        "Fashion apparel, footwear, and lifestyle gift cards.",
        "/brands/myntra.svg",
        "#E72744",
        "fashion-lifestyle",
        True,
        3,
    ),
    (
        "Zomato",
        "zomato",
        "Food delivery and restaurant dining vouchers.",
        "/brands/zomato.svg",
        "#E23744",
        "food-dining",
        True,
        4,
    ),
    (
        "Swiggy",
        "swiggy",
        "Food ordering and quick-commerce Instamart vouchers.",
        "/brands/swiggy.svg",
        "#FC8019",
        "food-dining",
        True,
        5,
    ),
    (
        "Netflix",
        "netflix",
        "Digital OTT entertainment subscription gift codes.",
        "/brands/netflix.svg",
        "#B81D24",
        "entertainment-ott",
        True,
        6,
    ),
    (
        "MakeMyTrip",
        "makemytrip",
        "Flight bookings, holiday packages, and hotel gift vouchers.",
        "/brands/makemytrip.svg",
        "#EB2226",
        "travel-hospitality",
        True,
        7,
    ),
    (
        "AJIO",
        "ajio",
        "Curated fashion, streetwear, and lifestyle vouchers.",
        "/brands/ajio.svg",
        "#2C4152",
        "fashion-lifestyle",
        True,
        8,
    ),
    (
        "Nykaa",
        "nykaa",
        "Beauty, skincare, fragrances, and personal care e-vouchers.",
        "/brands/nykaa.svg",
        "#FC2779",
        "fashion-lifestyle",
        True,
        9,
    ),
    (
        "BigBasket",
        "bigbasket",
        "Fresh groceries, pantry staples, and household supplies.",
        "/brands/bigbasket.svg",
        "#689F38",
        "grocery-essentials",
        False,
        10,
    ),
    (
        "BookMyShow",
        "bookmyshow",
        "Cinema tickets, concerts, and weekend live experiences.",
        "/brands/bookmyshow.svg",
        "#DC354B",
        "entertainment-ott",
        False,
        11,
    ),
    (
        "Udemy",
        "udemy",
        "Self-paced video courses across engineering, design, and business.",
        "/brands/udemy.svg",
        "#A435F0",
        "education-learning",
        False,
        12,
    ),
    (
        "Steam",
        "steam",
        "PC game store wallet gift cards and digital balance.",
        "/brands/steam.svg",
        "#1B2838",
        "gaming-digital",
        False,
        13,
    ),
    (
        "Uber",
        "uber",
        "On-demand city rides and Uber Eats credits.",
        "/brands/uber.svg",
        "#111111",
        "travel-hospitality",
        False,
        14,
    ),
]

_PRODUCTS = [
    (
        "amazon",
        "electronics-tech",
        "Amazon Shopping E-Gift Card",
        "amazon-shopping-e-gift-card",
        "Digital store credit redeemable across eligible Amazon India listings.",
        "GIFT_CARD",
    ),
    (
        "flipkart",
        "mobiles-accessories",
        "Flipkart Electronics E-Voucher",
        "flipkart-electronics-e-voucher",
        "Marketplace gift card usable on electronics, mobiles, and accessories.",
        "GIFT_CARD",
    ),
    (
        "myntra",
        "apparel-footwear",
        "Myntra Fashion Gift Card",
        "myntra-fashion-gift-card",
        "Digital apparel and lifestyle gift voucher.",
        "GIFT_CARD",
    ),
    (
        "zomato",
        "food-delivery",
        "Zomato Food Order Discount",
        "zomato-food-order-discount",
        "Order discount voucher valid on eligible food delivery orders.",
        "DISCOUNT_CODE",
    ),
    (
        "swiggy",
        "food-delivery",
        "Swiggy Food & Instamart Voucher",
        "swiggy-food-instamart-voucher",
        "Digital credit applicable on food delivery orders.",
        "DISCOUNT_CODE",
    ),
    (
        "netflix",
        "streaming-plans",
        "Netflix Subscription Gift Pass",
        "netflix-subscription-gift-pass",
        "Prepaid streaming subscription gift balance code.",
        "SUBSCRIPTION_CODE",
    ),
    (
        "makemytrip",
        "flights-hotels",
        "MakeMyTrip Flight & Hotel Voucher",
        "makemytrip-flight-hotel-voucher",
        "Travel e-gift voucher applicable to eligible bookings.",
        "GIFT_CARD",
    ),
    (
        "ajio",
        "apparel-footwear",
        "AJIO Style E-Gift Voucher",
        "ajio-style-e-gift-voucher",
        "Fashion e-gift code for AJIO storefront.",
        "GIFT_CARD",
    ),
    (
        "nykaa",
        "beauty-personal-care",
        "Nykaa Beauty & Wellness Card",
        "nykaa-beauty-wellness-card",
        "Prepaid e-gift voucher for beauty and personal care products.",
        "GIFT_CARD",
    ),
    (
        "bigbasket",
        "quick-commerce",
        "BigBasket Grocery E-Voucher",
        "bigbasket-grocery-e-voucher",
        "Grocery wallet top-up voucher for daily essentials.",
        "GIFT_CARD",
    ),
    (
        "bookmyshow",
        "movies-events",
        "BookMyShow Cinema Voucher",
        "bookmyshow-cinema-voucher",
        "Movie ticket and live event booking voucher.",
        "GIFT_CARD",
    ),
    (
        "udemy",
        "online-courses",
        "Udemy Learning Course Credit",
        "udemy-learning-course-credit",
        "Prepaid digital course voucher code.",
        "SUBSCRIPTION_CODE",
    ),
    (
        "steam",
        "pc-console-topups",
        "Steam Wallet Gift Code",
        "steam-wallet-gift-code",
        "Digital wallet top-up code for Steam Store.",
        "GIFT_CARD",
    ),
    (
        "uber",
        "rides-transit",
        "Uber Ride Credit Voucher",
        "uber-ride-credit-voucher",
        "Prepaid Uber rides balance gift voucher.",
        "GIFT_CARD",
    ),
]


def upgrade() -> None:
    """Upgrade schema cleanly with catalog, marketplace, cart, order, and payment tables."""
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("icon_key", sa.String(length=64), nullable=True),
        sa.Column("image_url", sa.String(length=512), nullable=True),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["parent_id"], ["categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_categories_id"), "categories", ["id"], unique=False)
    op.create_index(op.f("ix_categories_is_active"), "categories", ["is_active"], unique=False)
    op.create_index(op.f("ix_categories_parent_id"), "categories", ["parent_id"], unique=False)
    op.create_index(op.f("ix_categories_slug"), "categories", ["slug"], unique=True)

    op.create_table(
        "brands",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("logo_url", sa.String(length=512), nullable=True),
        sa.Column("accent_color", sa.String(length=32), nullable=True),
        sa.Column("primary_category_id", sa.Integer(), nullable=True),
        sa.Column("is_featured", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["primary_category_id"], ["categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_brands_id"), "brands", ["id"], unique=False)
    op.create_index(op.f("ix_brands_is_active"), "brands", ["is_active"], unique=False)
    op.create_index(op.f("ix_brands_is_featured"), "brands", ["is_featured"], unique=False)
    op.create_index(
        op.f("ix_brands_primary_category_id"),
        "brands",
        ["primary_category_id"],
        unique=False,
    )
    op.create_index(op.f("ix_brands_slug"), "brands", ["slug"], unique=True)

    op.create_table(
        "catalog_products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("coupon_type", sa.String(length=32), server_default="GIFT_CARD", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "coupon_type IN ('GIFT_CARD', 'DISCOUNT_CODE', "
            "'SUBSCRIPTION_CODE', 'CASHBACK_VOUCHER')",
            name="ck_catalog_products_coupon_type_valid",
        ),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_catalog_products_brand_id"), "catalog_products", ["brand_id"], unique=False
    )
    op.create_index(
        op.f("ix_catalog_products_category_id"),
        "catalog_products",
        ["category_id"],
        unique=False,
    )
    op.create_index(op.f("ix_catalog_products_id"), "catalog_products", ["id"], unique=False)
    op.create_index(
        op.f("ix_catalog_products_is_active"),
        "catalog_products",
        ["is_active"],
        unique=False,
    )
    op.create_index(op.f("ix_catalog_products_slug"), "catalog_products", ["slug"], unique=True)

    op.create_table(
        "seller_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("seller_status", sa.String(length=32), server_default="ACTIVE", nullable=False),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("accepted_terms_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "seller_status IN ('PENDING_APPROVAL', 'ACTIVE', 'SUSPENDED', 'DISABLED')",
            name="ck_seller_profiles_status_valid",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_seller_profiles_id"), "seller_profiles", ["id"], unique=False)
    op.create_index(
        op.f("ix_seller_profiles_is_demo"), "seller_profiles", ["is_demo"], unique=False
    )
    op.create_index(
        op.f("ix_seller_profiles_seller_status"),
        "seller_profiles",
        ["seller_status"],
        unique=False,
    )
    op.create_index(op.f("ix_seller_profiles_user_id"), "seller_profiles", ["user_id"], unique=True)

    op.create_table(
        "promotional_banners",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("banner_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("subtitle", sa.String(length=300), nullable=True),
        sa.Column("badge_text", sa.String(length=64), nullable=True),
        sa.Column("cta_label", sa.String(length=64), nullable=True),
        sa.Column("image_url", sa.String(length=512), nullable=False),
        sa.Column("mobile_image_url", sa.String(length=512), nullable=True),
        sa.Column("alt_text", sa.String(length=255), nullable=False),
        sa.Column("target_url", sa.String(length=512), nullable=False),
        sa.Column("theme_variant", sa.String(length=32), server_default="orange", nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("display_priority", sa.Integer(), server_default="100", nullable=False),
        sa.Column("placement", sa.String(length=64), server_default="homepage", nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "banner_type IN ('HERO', 'SECONDARY', 'CATEGORY', 'DEAL_OF_THE_DAY', "
            "'TRENDING', 'BRAND', 'FESTIVAL', 'NEW_ARRIVALS')",
            name="ck_promotional_banners_type_valid",
        ),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_promotional_banners_banner_type"),
        "promotional_banners",
        ["banner_type"],
        unique=False,
    )
    op.create_index(op.f("ix_promotional_banners_id"), "promotional_banners", ["id"], unique=False)
    op.create_index(
        op.f("ix_promotional_banners_is_active"),
        "promotional_banners",
        ["is_active"],
        unique=False,
    )
    op.create_index(
        op.f("ix_promotional_banners_is_demo"),
        "promotional_banners",
        ["is_demo"],
        unique=False,
    )

    op.create_table(
        "coupon_definitions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("catalog_product_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("coupon_type", sa.String(length=32), nullable=False),
        sa.Column("face_value", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=8), server_default="INR", nullable=False),
        sa.Column("discount_label", sa.String(length=64), nullable=True),
        sa.Column("standard_terms", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "coupon_type IN ('GIFT_CARD', 'DISCOUNT_CODE', "
            "'SUBSCRIPTION_CODE', 'CASHBACK_VOUCHER')",
            name="ck_coupon_definitions_coupon_type_valid",
        ),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["catalog_product_id"], ["catalog_products.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_coupon_definitions_brand_id"),
        "coupon_definitions",
        ["brand_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_definitions_catalog_product_id"),
        "coupon_definitions",
        ["catalog_product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_definitions_category_id"),
        "coupon_definitions",
        ["category_id"],
        unique=False,
    )
    op.create_index(op.f("ix_coupon_definitions_id"), "coupon_definitions", ["id"], unique=False)

    op.create_table(
        "coupon_listings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("seller_id", sa.Integer(), nullable=False),
        sa.Column("seller_profile_id", sa.Integer(), nullable=False),
        sa.Column("coupon_definition_id", sa.Integer(), nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("catalog_product_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("short_description", sa.String(length=300), nullable=False),
        sa.Column("coupon_type", sa.String(length=32), nullable=False),
        sa.Column("face_value", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("selling_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=8), server_default="INR", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("terms_and_conditions", sa.Text(), nullable=False),
        sa.Column("usage_restrictions", sa.Text(), nullable=True),
        sa.Column(
            "is_transferable_declared",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column("supporting_image_url", sa.String(length=512), nullable=True),
        sa.Column("listing_status", sa.String(length=32), server_default="DRAFT", nullable=False),
        sa.Column("is_trending", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("is_featured", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("selling_price > 0", name="ck_coupon_listings_price_positive"),
        sa.CheckConstraint(
            "face_value IS NULL OR face_value >= selling_price",
            name="ck_coupon_listings_face_value_gte_price",
        ),
        sa.CheckConstraint(
            "listing_status IN ('DRAFT', 'PENDING_REVIEW', 'ACTIVE', "
            "'PAUSED', 'SOLD_OUT', 'EXPIRED', 'ARCHIVED')",
            name="ck_coupon_listings_status_valid",
        ),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["catalog_product_id"], ["catalog_products.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["coupon_definition_id"],
            ["coupon_definitions.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_profile_id"], ["seller_profiles.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_coupon_listings_brand_id"), "coupon_listings", ["brand_id"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_catalog_product_id"),
        "coupon_listings",
        ["catalog_product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_listings_category_id"),
        "coupon_listings",
        ["category_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_listings_coupon_definition_id"),
        "coupon_listings",
        ["coupon_definition_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_listings_expires_at"), "coupon_listings", ["expires_at"], unique=False
    )
    op.create_index(op.f("ix_coupon_listings_id"), "coupon_listings", ["id"], unique=False)
    op.create_index(
        op.f("ix_coupon_listings_is_demo"), "coupon_listings", ["is_demo"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_is_featured"), "coupon_listings", ["is_featured"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_is_trending"), "coupon_listings", ["is_trending"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_listing_status"),
        "coupon_listings",
        ["listing_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_listings_published_at"), "coupon_listings", ["published_at"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_seller_id"), "coupon_listings", ["seller_id"], unique=False
    )
    op.create_index(
        op.f("ix_coupon_listings_seller_profile_id"),
        "coupon_listings",
        ["seller_profile_id"],
        unique=False,
    )
    op.create_index(op.f("ix_coupon_listings_slug"), "coupon_listings", ["slug"], unique=True)
    op.create_index(
        "ix_coupon_listings_status_expires",
        "coupon_listings",
        ["listing_status", "expires_at"],
        unique=False,
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_number", sa.String(length=32), nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column(
            "order_status", sa.String(length=32), server_default="PENDING_PAYMENT", nullable=False
        ),
        sa.Column("currency", sa.String(length=8), server_default="INR", nullable=False),
        sa.Column("subtotal_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "platform_fee_amount",
            sa.Numeric(precision=10, scale=2),
            server_default="0",
            nullable=False,
        ),
        sa.Column("total_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("is_demo_checkout", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "order_status IN ('PENDING_PAYMENT', 'PAYMENT_FAILED', 'CONFIRMED', 'CANCELLED')",
            name="ck_orders_status_valid",
        ),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("buyer_id", "idempotency_key", name="uq_orders_buyer_idempotency_key"),
    )
    op.create_index(op.f("ix_orders_buyer_id"), "orders", ["buyer_id"], unique=False)
    op.create_index(op.f("ix_orders_id"), "orders", ["id"], unique=False)
    op.create_index(op.f("ix_orders_order_number"), "orders", ["order_number"], unique=True)
    op.create_index(op.f("ix_orders_order_status"), "orders", ["order_status"], unique=False)

    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("seller_id", sa.Integer(), nullable=False),
        sa.Column("listing_title_snapshot", sa.String(length=160), nullable=False),
        sa.Column("brand_name_snapshot", sa.String(length=100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("line_total", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_order_items_quantity_positive"),
        sa.ForeignKeyConstraint(["listing_id"], ["coupon_listings.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_order_items_id"), "order_items", ["id"], unique=False)
    op.create_index(op.f("ix_order_items_listing_id"), "order_items", ["listing_id"], unique=False)
    op.create_index(op.f("ix_order_items_order_id"), "order_items", ["order_id"], unique=False)
    op.create_index(op.f("ix_order_items_seller_id"), "order_items", ["seller_id"], unique=False)

    op.create_table(
        "payment_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), server_default="NONE", nullable=False),
        sa.Column("provider_payment_id", sa.String(length=128), nullable=True),
        sa.Column(
            "payment_status",
            sa.String(length=40),
            server_default="PAYMENT_GATEWAY_NOT_CONFIGURED",
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=8), server_default="INR", nullable=False),
        sa.Column("status_reason", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "payment_status IN ('PAYMENT_GATEWAY_NOT_CONFIGURED', 'PENDING', "
            "'AUTHORIZED', 'CAPTURED', 'FAILED', 'CANCELLED')",
            name="ck_payment_records_status_valid",
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_payment_records_id"), "payment_records", ["id"], unique=False)
    op.create_index(
        op.f("ix_payment_records_order_id"), "payment_records", ["order_id"], unique=False
    )
    op.create_index(
        op.f("ix_payment_records_payment_status"),
        "payment_records",
        ["payment_status"],
        unique=False,
    )

    op.create_table(
        "coupon_inventory_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("code_ciphertext", sa.Text(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("code_hint", sa.String(length=16), nullable=False),
        sa.Column(
            "inventory_status", sa.String(length=24), server_default="AVAILABLE", nullable=False
        ),
        sa.Column("order_item_id", sa.Integer(), nullable=True),
        sa.Column("reserved_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "inventory_status IN ('AVAILABLE', 'RESERVED', 'SOLD', 'VOIDED')",
            name="ck_coupon_inventory_status_valid",
        ),
        sa.ForeignKeyConstraint(["listing_id"], ["coupon_listings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["order_item_id"], ["order_items.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "listing_id", "code_hash", name="uq_coupon_inventory_listing_code_hash"
        ),
    )
    op.create_index(
        op.f("ix_coupon_inventory_items_code_hash"),
        "coupon_inventory_items",
        ["code_hash"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_inventory_items_id"),
        "coupon_inventory_items",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_inventory_items_inventory_status"),
        "coupon_inventory_items",
        ["inventory_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_inventory_items_listing_id"),
        "coupon_inventory_items",
        ["listing_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_inventory_items_order_item_id"),
        "coupon_inventory_items",
        ["order_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_coupon_inventory_listing_status",
        "coupon_inventory_items",
        ["listing_id", "inventory_status"],
        unique=False,
    )

    op.create_table(
        "carts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("cart_scope", sa.String(length=16), server_default="GUEST", nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("guest_token_hash", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=24), server_default="ACTIVE", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("cart_scope IN ('GUEST', 'USER')", name="ck_carts_scope_valid"),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'CONVERTED', 'ABANDONED')",
            name="ck_carts_status_valid",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_carts_expires_at"), "carts", ["expires_at"], unique=False)
    op.create_index(op.f("ix_carts_guest_token_hash"), "carts", ["guest_token_hash"], unique=True)
    op.create_index(op.f("ix_carts_id"), "carts", ["id"], unique=False)
    op.create_index(op.f("ix_carts_status"), "carts", ["status"], unique=False)
    op.create_index(op.f("ix_carts_user_id"), "carts", ["user_id"], unique=False)
    op.create_index("ix_carts_user_status", "carts", ["user_id", "status"], unique=False)

    op.create_table(
        "cart_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cart_id", sa.String(length=36), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default="1", nullable=False),
        sa.Column("unit_price_snapshot", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
        sa.ForeignKeyConstraint(["cart_id"], ["carts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["listing_id"], ["coupon_listings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cart_id", "listing_id", name="uq_cart_items_cart_listing"),
    )
    op.create_index(op.f("ix_cart_items_cart_id"), "cart_items", ["cart_id"], unique=False)
    op.create_index(op.f("ix_cart_items_id"), "cart_items", ["id"], unique=False)
    op.create_index(op.f("ix_cart_items_listing_id"), "cart_items", ["listing_id"], unique=False)

    op.create_table(
        "wishlist_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["listing_id"], ["coupon_listings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "listing_id", name="uq_wishlist_user_listing"),
    )
    op.create_index(op.f("ix_wishlist_items_id"), "wishlist_items", ["id"], unique=False)
    op.create_index(
        op.f("ix_wishlist_items_listing_id"), "wishlist_items", ["listing_id"], unique=False
    )
    op.create_index(op.f("ix_wishlist_items_user_id"), "wishlist_items", ["user_id"], unique=False)

    op.create_table(
        "user_notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("notification_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("link_url", sa.String(length=512), nullable=True),
        sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_user_notifications_created_at"),
        "user_notifications",
        ["created_at"],
        unique=False,
    )
    op.create_index(op.f("ix_user_notifications_id"), "user_notifications", ["id"], unique=False)
    op.create_index(
        op.f("ix_user_notifications_is_read"), "user_notifications", ["is_read"], unique=False
    )
    op.create_index(
        op.f("ix_user_notifications_user_id"),
        "user_notifications",
        ["user_id"],
        unique=False,
    )

    # Seed canonical master catalog (departments, subcategories, approved brands, catalog products)
    bind = op.get_bind()
    categories_tbl = sa.table(
        "categories",
        sa.column("name", sa.String),
        sa.column("slug", sa.String),
        sa.column("description", sa.Text),
        sa.column("icon_key", sa.String),
        sa.column("image_url", sa.String),
        sa.column("parent_id", sa.Integer),
        sa.column("display_order", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        categories_tbl,
        [
            {
                "name": name,
                "slug": slug,
                "description": desc,
                "icon_key": icon_key,
                "image_url": image_url,
                "parent_id": None,
                "display_order": order,
                "is_active": True,
            }
            for name, slug, desc, icon_key, image_url, order in _TOP_CATEGORIES
        ],
    )

    cat_rows = bind.execute(sa.text("SELECT id, slug FROM categories")).fetchall()
    cat_id_by_slug = {row[1]: row[0] for row in cat_rows}

    op.bulk_insert(
        categories_tbl,
        [
            {
                "name": name,
                "slug": slug,
                "description": desc,
                "icon_key": icon_key,
                "image_url": image_url,
                "parent_id": cat_id_by_slug[parent_slug],
                "display_order": order,
                "is_active": True,
            }
            for name, slug, desc, icon_key, image_url, parent_slug, order in _SUBCATEGORIES
        ],
    )

    cat_rows = bind.execute(sa.text("SELECT id, slug FROM categories")).fetchall()
    cat_id_by_slug = {row[1]: row[0] for row in cat_rows}

    brands_tbl = sa.table(
        "brands",
        sa.column("name", sa.String),
        sa.column("slug", sa.String),
        sa.column("description", sa.Text),
        sa.column("logo_url", sa.String),
        sa.column("accent_color", sa.String),
        sa.column("primary_category_id", sa.Integer),
        sa.column("is_featured", sa.Boolean),
        sa.column("display_order", sa.Integer),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        brands_tbl,
        [
            {
                "name": name,
                "slug": slug,
                "description": desc,
                "logo_url": logo_url,
                "accent_color": color,
                "primary_category_id": cat_id_by_slug[cat_slug],
                "is_featured": featured,
                "display_order": order,
                "is_active": True,
            }
            for name, slug, desc, logo_url, color, cat_slug, featured, order in _BRANDS
        ],
    )

    brand_rows = bind.execute(sa.text("SELECT id, slug FROM brands")).fetchall()
    brand_id_by_slug = {row[1]: row[0] for row in brand_rows}

    products_tbl = sa.table(
        "catalog_products",
        sa.column("brand_id", sa.Integer),
        sa.column("category_id", sa.Integer),
        sa.column("name", sa.String),
        sa.column("slug", sa.String),
        sa.column("description", sa.Text),
        sa.column("coupon_type", sa.String),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        products_tbl,
        [
            {
                "brand_id": brand_id_by_slug[b_slug],
                "category_id": cat_id_by_slug[c_slug],
                "name": name,
                "slug": slug,
                "description": desc,
                "coupon_type": ctype,
                "is_active": True,
            }
            for b_slug, c_slug, name, slug, desc, ctype in _PRODUCTS
        ],
    )


def downgrade() -> None:
    """Downgrade cleanly in reverse dependency order."""
    op.drop_table("user_notifications")
    op.drop_table("wishlist_items")
    op.drop_table("cart_items")
    op.drop_table("carts")
    op.drop_table("coupon_inventory_items")
    op.drop_table("payment_records")
    op.drop_table("order_items")
    op.drop_table("orders")
    op.drop_table("coupon_listings")
    op.drop_table("coupon_definitions")
    op.drop_table("promotional_banners")
    op.drop_table("seller_profiles")
    op.drop_table("catalog_products")
    op.drop_table("brands")
    op.drop_table("categories")
