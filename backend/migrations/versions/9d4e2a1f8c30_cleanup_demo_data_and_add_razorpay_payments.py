"""cleanup_demo_data_and_add_razorpay_payments

Revision ID: 9d4e2a1f8c30
Revises: 7c2f4b8e9a10
Create Date: 2026-12-02 00:40:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9d4e2a1f8c30"
down_revision: Union[str, Sequence[str], None] = "7c2f4b8e9a10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PLATFORM_BANNERS = [
    (
        "HERO",
        "Verified Gift Vouchers & Digital Coupons",
        (
            "Discover unused vouchers listed directly by CouponMart sellers across "
            "leading Indian brands."
        ),
        "Verified Marketplace",
        "Explore Offers",
        "/couponmart-hero-banner.png",
        "/couponmart-hero-banner.png",
        "CouponMart verified marketplace hero showcase",
        "/offers",
        "chocolate",
        1,
        "homepage_hero",
    ),
    (
        "HERO",
        "Save Across Food, Travel, Fashion & Tech",
        (
            "Browse verified coupon listings by brand, category, and expiry with "
            "protected credential storage."
        ),
        "Featured Categories",
        "Browse Categories",
        "/couponmart-cta-banner.png",
        "/couponmart-cta-banner.png",
        "CouponMart featured categories showcase",
        "/categories",
        "orange",
        2,
        "homepage_hero",
    ),
    (
        "HERO",
        "Turn Unused Rewards Into Real Value",
        (
            "Activate seller access from Account Settings and publish transferable "
            "coupons cleanly from one workspace."
        ),
        "Sell on CouponMart",
        "Start Selling",
        "/couponmart-seller-banner.png",
        "/couponmart-seller-banner.png",
        "CouponMart seller marketplace showcase",
        "/dashboard?tab=become-seller",
        "cream",
        3,
        "homepage_hero",
    ),
    (
        "SECONDARY",
        "Electronics & Tech Vouchers",
        "Explore electronics, smartphone, laptop, and accessory coupon listings.",
        "Electronics",
        "View Tech",
        "/couponmart-electronics.png",
        "/couponmart-electronics.png",
        "Electronics and tech vouchers showcase",
        "/categories/electronics-tech",
        "blue",
        1,
        "homepage_secondary",
    ),
    (
        "SECONDARY",
        "Fashion & Lifestyle Deals",
        "Browse apparel, footwear, and beauty voucher listings from sellers.",
        "Lifestyle",
        "Explore Fashion",
        "/couponmart-bag.png",
        "/couponmart-bag.png",
        "Fashion and lifestyle vouchers showcase",
        "/categories/fashion-lifestyle",
        "pink",
        2,
        "homepage_secondary",
    ),
    (
        "NEW_ARRIVALS",
        "New Arrivals",
        "Freshly Published Seller Vouchers & Gift Cards",
        "Latest",
        "Explore Now",
        "/couponmart-beauty.png",
        "/couponmart-beauty.png",
        "New arrivals coupon showcase",
        "/offers?filter=new_arrivals",
        "purple",
        1,
        "homepage_bottom",
    ),
    (
        "DEAL_OF_THE_DAY",
        "Featured Highlights",
        "Explore Seller-Listed Offers & Active Savings",
        "Featured",
        "View Deals",
        "/couponmart-home-living.png",
        "/couponmart-home-living.png",
        "Featured marketplace highlights showcase",
        "/offers?filter=deal_of_the_day",
        "green",
        2,
        "homepage_bottom",
    ),
    (
        "TRENDING",
        "Recent Trends",
        "Most Explored Categories & Verified Brands",
        "Trending",
        "Explore Trends",
        "/couponmart-travel.png",
        "/couponmart-travel.png",
        "Trending categories and brands showcase",
        "/offers?filter=recent",
        "indigo",
        3,
        "homepage_bottom",
    ),
]


def upgrade() -> None:
    bind = op.get_bind()

    # 1. Remove seeded demo marketplace rows while preserving real user records.
    bind.execute(
        sa.text(
            "DELETE FROM wishlist_items WHERE listing_id IN "
            "(SELECT id FROM coupon_listings WHERE is_demo = :t)"
        ),
        {"t": True},
    )
    bind.execute(
        sa.text(
            "DELETE FROM cart_items WHERE listing_id IN "
            "(SELECT id FROM coupon_listings WHERE is_demo = :t)"
        ),
        {"t": True},
    )
    bind.execute(
        sa.text(
            "DELETE FROM coupon_inventory_items WHERE listing_id IN "
            "(SELECT id FROM coupon_listings WHERE is_demo = :t)"
        ),
        {"t": True},
    )
    bind.execute(
        sa.text(
            "DELETE FROM order_items WHERE listing_id IN "
            "(SELECT id FROM coupon_listings WHERE is_demo = :t)"
        ),
        {"t": True},
    )
    bind.execute(
        sa.text(
            "DELETE FROM payment_records WHERE order_id IN ("
            "SELECT id FROM orders WHERE is_demo_checkout = :t AND id NOT IN "
            "(SELECT DISTINCT order_id FROM order_items))"
        ),
        {"t": True},
    )
    bind.execute(
        sa.text(
            "DELETE FROM orders WHERE is_demo_checkout = :t AND id NOT IN "
            "(SELECT DISTINCT order_id FROM order_items)"
        ),
        {"t": True},
    )
    bind.execute(sa.text("DELETE FROM coupon_listings WHERE is_demo = :t"), {"t": True})
    bind.execute(
        sa.text(
            "DELETE FROM coupon_definitions WHERE created_by_user_id IN "
            "(SELECT id FROM users WHERE email = :demo_email)"
        ),
        {"demo_email": "demo-catalog@couponmart.local"},
    )
    bind.execute(sa.text("DELETE FROM promotional_banners WHERE is_demo = :t"), {"t": True})
    bind.execute(
        sa.text(
            "DELETE FROM seller_profiles WHERE is_demo = :t OR user_id IN "
            "(SELECT id FROM users WHERE email = :demo_email)"
        ),
        {"t": True, "demo_email": "demo-catalog@couponmart.local"},
    )
    bind.execute(
        sa.text(
            "DELETE FROM user_notifications WHERE user_id IN "
            "(SELECT id FROM users WHERE email = :demo_email)"
        ),
        {"demo_email": "demo-catalog@couponmart.local"},
    )
    bind.execute(
        sa.text(
            "DELETE FROM user_roles WHERE user_id IN "
            "(SELECT id FROM users WHERE email = :demo_email)"
        ),
        {"demo_email": "demo-catalog@couponmart.local"},
    )
    bind.execute(
        sa.text("DELETE FROM users WHERE email = :demo_email"),
        {"demo_email": "demo-catalog@couponmart.local"},
    )

    # 2. Switch Flipkart brand logo to the authentic official Flipkart asset.
    bind.execute(
        sa.text("UPDATE brands SET logo_url = '/brands/flipkart.png' WHERE slug = 'flipkart'")
    )

    # 3. Ensure non-demo platform banners exist for homepage hero/secondary/bottom panels.
    existing_banners = bind.execute(
        sa.text("SELECT COUNT(*) FROM promotional_banners")
    ).scalar_one()
    if int(existing_banners or 0) == 0:
        banners_tbl = sa.table(
            "promotional_banners",
            sa.column("banner_type", sa.String),
            sa.column("title", sa.String),
            sa.column("subtitle", sa.String),
            sa.column("badge_text", sa.String),
            sa.column("cta_label", sa.String),
            sa.column("image_url", sa.String),
            sa.column("mobile_image_url", sa.String),
            sa.column("alt_text", sa.String),
            sa.column("target_url", sa.String),
            sa.column("theme_variant", sa.String),
            sa.column("is_active", sa.Boolean),
            sa.column("display_priority", sa.Integer),
            sa.column("placement", sa.String),
            sa.column("is_demo", sa.Boolean),
        )
        op.bulk_insert(
            banners_tbl,
            [
                {
                    "banner_type": b_type,
                    "title": title,
                    "subtitle": subtitle,
                    "badge_text": badge,
                    "cta_label": cta,
                    "image_url": img,
                    "mobile_image_url": mob_img,
                    "alt_text": alt,
                    "target_url": target,
                    "theme_variant": theme,
                    "is_active": True,
                    "display_priority": prio,
                    "placement": placement,
                    "is_demo": False,
                }
                for (
                    b_type,
                    title,
                    subtitle,
                    badge,
                    cta,
                    img,
                    mob_img,
                    alt,
                    target,
                    theme,
                    prio,
                    placement,
                ) in _PLATFORM_BANNERS
            ],
        )

    # 4. Drop obsolete demo flag indexes and columns safely.
    op.drop_index(op.f("ix_seller_profiles_is_demo"), table_name="seller_profiles")
    with op.batch_alter_table("seller_profiles") as batch_op:
        batch_op.drop_column("is_demo")

    op.drop_index(op.f("ix_promotional_banners_is_demo"), table_name="promotional_banners")
    with op.batch_alter_table("promotional_banners") as batch_op:
        batch_op.drop_column("is_demo")

    op.drop_index(op.f("ix_coupon_listings_is_demo"), table_name="coupon_listings")
    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.drop_column("is_demo")

    # 5. Add sold_at timestamp on inventory items.
    with op.batch_alter_table("coupon_inventory_items") as batch_op:
        batch_op.add_column(sa.Column("sold_at", sa.DateTime(timezone=True), nullable=True))

    # 6. Upgrade orders schema to support Razorpay states & reservation expiration cleanly.
    bind.execute(
        sa.text("UPDATE orders SET order_status = 'COMPLETED' WHERE order_status = 'CONFIRMED'")
    )
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_constraint("ck_orders_status_valid", type_="check")
        batch_op.drop_column("is_demo_checkout")
        batch_op.add_column(
            sa.Column("reservation_expires_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_check_constraint(
            "ck_orders_status_valid",
            "order_status IN ('PENDING_PAYMENT', 'PAID', 'PROCESSING', 'COMPLETED', "
            "'CANCELLED', 'PAYMENT_FAILED', 'REFUNDED', 'DISPUTED')",
        )
    op.create_index(
        op.f("ix_orders_reservation_expires_at"),
        "orders",
        ["reservation_expires_at"],
        unique=False,
    )

    # 7. Upgrade payment_records schema for Razorpay order/payment verification & tracking.
    bind.execute(
        sa.text(
            "UPDATE payment_records SET payment_status = 'CANCELLED' "
            "WHERE payment_status = 'PAYMENT_GATEWAY_NOT_CONFIGURED'"
        )
    )
    bind.execute(
        sa.text("UPDATE payment_records SET provider = 'razorpay' WHERE provider = 'NONE'")
    )
    with op.batch_alter_table("payment_records") as batch_op:
        batch_op.drop_constraint("ck_payment_records_status_valid", type_="check")
        batch_op.alter_column(
            "provider",
            existing_type=sa.String(length=32),
            server_default="razorpay",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "payment_status",
            existing_type=sa.String(length=40),
            server_default="CREATED",
            existing_nullable=False,
        )
        batch_op.add_column(sa.Column("provider_order_id", sa.String(length=128), nullable=True))
        batch_op.add_column(
            sa.Column(
                "provider_signature_verified",
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("amount_subunits", sa.Integer(), server_default="0", nullable=False)
        )
        batch_op.add_column(sa.Column("idempotency_key", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("failure_code", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("failure_description", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_check_constraint(
            "ck_payment_records_status_valid",
            "payment_status IN ('CREATED', 'PENDING', 'AUTHORIZED', 'CAPTURED', "
            "'FAILED', 'CANCELLED', 'REFUNDED', 'PARTIALLY_REFUNDED')",
        )
    op.create_index(
        op.f("ix_payment_records_provider_order_id"),
        "payment_records",
        ["provider_order_id"],
        unique=True,
    )
    op.create_index(
        op.f("ix_payment_records_provider_payment_id"),
        "payment_records",
        ["provider_payment_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_payment_records_idempotency_key"),
        "payment_records",
        ["idempotency_key"],
        unique=False,
    )

    # 8. Create payment_webhook_events for idempotent, replay-protected Razorpay webhooks.
    op.create_table(
        "payment_webhook_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), server_default="razorpay", nullable=False),
        sa.Column("event_dedupe_key", sa.String(length=128), nullable=False),
        sa.Column("provider_event_id", sa.String(length=128), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("provider_order_id", sa.String(length=128), nullable=True),
        sa.Column("provider_payment_id", sa.String(length=128), nullable=True),
        sa.Column("signature_valid", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "processing_status", sa.String(length=32), server_default="PROCESSED", nullable=False
        ),
        sa.Column("processing_notes", sa.String(length=255), nullable=True),
        sa.Column("payload_summary", sa.Text(), nullable=True),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "processing_status IN ('PROCESSED', 'IGNORED', 'FAILED')",
            name="ck_payment_webhook_events_status_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_payment_webhook_events_id"),
        "payment_webhook_events",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_payment_webhook_events_event_dedupe_key"),
        "payment_webhook_events",
        ["event_dedupe_key"],
        unique=True,
    )
    op.create_index(
        op.f("ix_payment_webhook_events_provider_event_id"),
        "payment_webhook_events",
        ["provider_event_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_payment_webhook_events_event_type"),
        "payment_webhook_events",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_payment_webhook_events_provider_order_id"),
        "payment_webhook_events",
        ["provider_order_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_payment_webhook_events_provider_payment_id"),
        "payment_webhook_events",
        ["provider_payment_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("payment_webhook_events")

    op.drop_index(op.f("ix_payment_records_idempotency_key"), table_name="payment_records")
    op.drop_index(op.f("ix_payment_records_provider_payment_id"), table_name="payment_records")
    op.drop_index(op.f("ix_payment_records_provider_order_id"), table_name="payment_records")
    with op.batch_alter_table("payment_records") as batch_op:
        batch_op.drop_constraint("ck_payment_records_status_valid", type_="check")
        batch_op.drop_column("verified_at")
        batch_op.drop_column("failure_description")
        batch_op.drop_column("failure_code")
        batch_op.drop_column("idempotency_key")
        batch_op.drop_column("amount_subunits")
        batch_op.drop_column("provider_signature_verified")
        batch_op.drop_column("provider_order_id")
        batch_op.alter_column(
            "payment_status",
            existing_type=sa.String(length=40),
            server_default="PAYMENT_GATEWAY_NOT_CONFIGURED",
            existing_nullable=False,
        )
        batch_op.alter_column(
            "provider",
            existing_type=sa.String(length=32),
            server_default="NONE",
            existing_nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_payment_records_status_valid",
            "payment_status IN ('PAYMENT_GATEWAY_NOT_CONFIGURED', 'PENDING', "
            "'AUTHORIZED', 'CAPTURED', 'FAILED', 'CANCELLED')",
        )

    op.drop_index(op.f("ix_orders_reservation_expires_at"), table_name="orders")
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE orders SET order_status = 'CONFIRMED' "
            "WHERE order_status IN ('PAID', 'PROCESSING', 'COMPLETED')"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE orders SET order_status = 'CANCELLED' "
            "WHERE order_status IN ('REFUNDED', 'DISPUTED')"
        )
    )
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_constraint("ck_orders_status_valid", type_="check")
        batch_op.drop_column("paid_at")
        batch_op.drop_column("reservation_expires_at")
        batch_op.add_column(
            sa.Column("is_demo_checkout", sa.Boolean(), server_default=sa.true(), nullable=False)
        )
        batch_op.create_check_constraint(
            "ck_orders_status_valid",
            "order_status IN ('PENDING_PAYMENT', 'PAYMENT_FAILED', 'CONFIRMED', 'CANCELLED')",
        )

    with op.batch_alter_table("coupon_inventory_items") as batch_op:
        batch_op.drop_column("sold_at")

    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.add_column(
            sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
    op.create_index(
        op.f("ix_coupon_listings_is_demo"), "coupon_listings", ["is_demo"], unique=False
    )

    with op.batch_alter_table("promotional_banners") as batch_op:
        batch_op.add_column(
            sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
    op.create_index(
        op.f("ix_promotional_banners_is_demo"), "promotional_banners", ["is_demo"], unique=False
    )

    with op.batch_alter_table("seller_profiles") as batch_op:
        batch_op.add_column(
            sa.Column("is_demo", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
    op.create_index(
        op.f("ix_seller_profiles_is_demo"), "seller_profiles", ["is_demo"], unique=False
    )

    bind.execute(
        sa.text("UPDATE brands SET logo_url = '/brands/flipkart.svg' WHERE slug = 'flipkart'")
    )
