"""add_promo_entitlements_and_internal_mode

Revision ID: f2b9d4c7a318
Revises: e1f4c8d9b215
Create Date: 2026-12-02 05:15:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f2b9d4c7a318"
down_revision: Union[str, Sequence[str], None] = "e1f4c8d9b215"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("coupon_inventory_items", schema=None) as batch_op:
        batch_op.drop_constraint("ck_coupon_inventory_mode_valid", type_="check")
        batch_op.alter_column(
            "inventory_mode",
            existing_type=sa.String(length=16),
            type_=sa.String(length=32),
            existing_nullable=False,
            existing_server_default="REAL",
        )
    op.execute(
        "UPDATE coupon_inventory_items "
        "SET inventory_mode = 'INTERNAL_ENTITLEMENT' "
        "WHERE inventory_mode = 'DEMO'"
    )
    with op.batch_alter_table("coupon_inventory_items", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "ck_coupon_inventory_mode_valid",
            "inventory_mode IN ('INTERNAL_ENTITLEMENT', 'REAL')",
        )

    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.drop_constraint("ck_orders_mode_valid", type_="check")
        batch_op.alter_column(
            "order_mode",
            existing_type=sa.String(length=16),
            type_=sa.String(length=32),
            existing_nullable=False,
            existing_server_default="REAL",
        )
    op.execute("UPDATE orders SET order_mode = 'INTERNAL_ENTITLEMENT' WHERE order_mode = 'DEMO'")
    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.create_check_constraint(
            "ck_orders_mode_valid",
            "order_mode IN ('INTERNAL_ENTITLEMENT', 'REAL')",
        )

    op.create_table(
        "promo_entitlements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entitlement_code_ciphertext", sa.Text(), nullable=False),
        sa.Column("entitlement_code_hash", sa.String(length=64), nullable=False),
        sa.Column("code_hint", sa.String(length=16), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("order_item_id", sa.Integer(), nullable=False),
        sa.Column("inventory_item_id", sa.Integer(), nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("brand_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("title_snapshot", sa.String(length=160), nullable=False),
        sa.Column("benefit_summary", sa.String(length=255), nullable=False),
        sa.Column("min_purchase_amount", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column(
            "entitlement_status",
            sa.String(length=24),
            server_default="ISSUED",
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "issued_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("redeemed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("redemption_receipt_code", sa.String(length=32), nullable=True),
        sa.Column("redemption_order_reference", sa.String(length=64), nullable=True),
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
            "entitlement_status IN ('ISSUED', 'REDEEMED', 'EXPIRED', 'CANCELLED')",
            name="ck_promo_entitlements_status_valid",
        ),
        sa.ForeignKeyConstraint(["brand_id"], ["brands.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["inventory_item_id"], ["coupon_inventory_items.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["listing_id"], ["coupon_listings.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["order_item_id"], ["order_items.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entitlement_code_hash", name="uq_promo_entitlements_code_hash"),
        sa.UniqueConstraint("inventory_item_id", name="uq_promo_entitlements_inventory_item"),
        sa.UniqueConstraint("redemption_receipt_code", name="uq_promo_entitlements_receipt"),
    )
    op.create_index("ix_promo_entitlements_id", "promo_entitlements", ["id"], unique=False)
    op.create_index(
        "ix_promo_entitlements_order_id", "promo_entitlements", ["order_id"], unique=False
    )
    op.create_index(
        "ix_promo_entitlements_buyer_id", "promo_entitlements", ["buyer_id"], unique=False
    )
    op.create_index(
        "ix_promo_entitlements_entitlement_status",
        "promo_entitlements",
        ["entitlement_status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_promo_entitlements_entitlement_status", table_name="promo_entitlements")
    op.drop_index("ix_promo_entitlements_buyer_id", table_name="promo_entitlements")
    op.drop_index("ix_promo_entitlements_order_id", table_name="promo_entitlements")
    op.drop_index("ix_promo_entitlements_id", table_name="promo_entitlements")
    op.drop_table("promo_entitlements")

    op.execute("UPDATE orders SET order_mode = 'DEMO' WHERE order_mode = 'INTERNAL_ENTITLEMENT'")
    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.drop_constraint("ck_orders_mode_valid", type_="check")
        batch_op.alter_column(
            "order_mode",
            existing_type=sa.String(length=32),
            type_=sa.String(length=16),
            existing_nullable=False,
            existing_server_default="REAL",
        )
        batch_op.create_check_constraint(
            "ck_orders_mode_valid",
            "order_mode IN ('DEMO', 'REAL')",
        )

    op.execute(
        "UPDATE coupon_inventory_items "
        "SET inventory_mode = 'DEMO' "
        "WHERE inventory_mode = 'INTERNAL_ENTITLEMENT'"
    )
    with op.batch_alter_table("coupon_inventory_items", schema=None) as batch_op:
        batch_op.drop_constraint("ck_coupon_inventory_mode_valid", type_="check")
        batch_op.alter_column(
            "inventory_mode",
            existing_type=sa.String(length=32),
            type_=sa.String(length=16),
            existing_nullable=False,
            existing_server_default="REAL",
        )
        batch_op.create_check_constraint(
            "ck_coupon_inventory_mode_valid",
            "inventory_mode IN ('DEMO', 'REAL')",
        )
