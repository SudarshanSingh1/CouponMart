"""add_listing_redemption_schedule_and_csv_inventory

Revision ID: d8f1b3a6c209
Revises: c4a8e2d9f107
Create Date: 2026-12-02 04:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8f1b3a6c209"
down_revision: Union[str, Sequence[str], None] = "c4a8e2d9f107"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.add_column(
            sa.Column("min_purchase_amount", sa.Numeric(precision=10, scale=2), nullable=True)
        )
        batch_op.add_column(sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("redemption_instructions", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "fulfillment_method",
                sa.String(length=32),
                server_default="ENCRYPTED_CODE_VAULT",
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            "ck_coupon_listings_min_purchase_nonneg",
            "min_purchase_amount IS NULL OR min_purchase_amount >= 0",
        )
        batch_op.create_check_constraint(
            "ck_coupon_listings_fulfillment_valid",
            "fulfillment_method IN ('ENCRYPTED_CODE_VAULT', 'PROMO_ENTITLEMENT')",
        )

    op.create_index(
        op.f("ix_coupon_listings_starts_at"),
        "coupon_listings",
        ["starts_at"],
        unique=False,
    )

    with op.batch_alter_table("coupon_inventory_items") as batch_op:
        batch_op.add_column(sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.drop_constraint("ck_coupon_inventory_status_valid", type_="check")
        batch_op.create_check_constraint(
            "ck_coupon_inventory_status_valid",
            "inventory_status IN ('AVAILABLE', 'RESERVED', 'SOLD', 'VOIDED', 'EXPIRED')",
        )

    op.create_index(
        op.f("ix_coupon_inventory_items_expires_at"),
        "coupon_inventory_items",
        ["expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_coupon_inventory_items_expires_at"),
        table_name="coupon_inventory_items",
    )

    with op.batch_alter_table("coupon_inventory_items") as batch_op:
        batch_op.drop_constraint("ck_coupon_inventory_status_valid", type_="check")
        batch_op.create_check_constraint(
            "ck_coupon_inventory_status_valid",
            "inventory_status IN ('AVAILABLE', 'RESERVED', 'SOLD', 'VOIDED')",
        )
        batch_op.drop_column("expires_at")

    op.drop_index(op.f("ix_coupon_listings_starts_at"), table_name="coupon_listings")

    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.drop_constraint("ck_coupon_listings_fulfillment_valid", type_="check")
        batch_op.drop_constraint("ck_coupon_listings_min_purchase_nonneg", type_="check")
        batch_op.drop_column("fulfillment_method")
        batch_op.drop_column("redemption_instructions")
        batch_op.drop_column("starts_at")
        batch_op.drop_column("min_purchase_amount")
