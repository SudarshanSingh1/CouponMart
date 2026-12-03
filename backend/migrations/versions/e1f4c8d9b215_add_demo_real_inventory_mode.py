"""add_demo_real_inventory_mode

Revision ID: e1f4c8d9b215
Revises: d8f1b3a6c209
Create Date: 2026-12-02 04:52:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e1f4c8d9b215"
down_revision: Union[str, Sequence[str], None] = "d8f1b3a6c209"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("coupon_inventory_items", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "inventory_mode",
                sa.String(length=16),
                nullable=False,
                server_default="REAL",
            )
        )
        batch_op.create_check_constraint(
            "ck_coupon_inventory_mode_valid",
            "inventory_mode IN ('DEMO', 'REAL')",
        )
        batch_op.create_index(
            "ix_coupon_inventory_items_inventory_mode",
            ["inventory_mode"],
            unique=False,
        )
        batch_op.create_index(
            "ix_coupon_inventory_listing_mode_status",
            ["listing_id", "inventory_mode", "inventory_status"],
            unique=False,
        )

    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "order_mode",
                sa.String(length=16),
                nullable=False,
                server_default="REAL",
            )
        )
        batch_op.create_check_constraint(
            "ck_orders_mode_valid",
            "order_mode IN ('DEMO', 'REAL')",
        )
        batch_op.create_index("ix_orders_order_mode", ["order_mode"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.drop_index("ix_orders_order_mode")
        batch_op.drop_constraint("ck_orders_mode_valid", type_="check")
        batch_op.drop_column("order_mode")

    with op.batch_alter_table("coupon_inventory_items", schema=None) as batch_op:
        batch_op.drop_index("ix_coupon_inventory_listing_mode_status")
        batch_op.drop_index("ix_coupon_inventory_items_inventory_mode")
        batch_op.drop_constraint("ck_coupon_inventory_mode_valid", type_="check")
        batch_op.drop_column("inventory_mode")
