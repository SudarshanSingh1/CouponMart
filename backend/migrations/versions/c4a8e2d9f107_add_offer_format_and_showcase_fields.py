"""add_offer_format_and_showcase_fields

Revision ID: c4a8e2d9f107
Revises: b2f7c9e4d103
Create Date: 2026-12-02 03:58:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4a8e2d9f107"
down_revision: Union[str, Sequence[str], None] = "b2f7c9e4d103"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OFFER_FORMAT_CK = (
    "offer_format IN ('FLAT_DISCOUNT', 'PERCENTAGE_DISCOUNT', 'CASHBACK_OFFER', "
    "'BOGO_OFFER', 'FIXED_VALUE_COUPON', 'CATEGORY_DISCOUNT', 'BRAND_DISCOUNT', "
    "'PRODUCT_OFFER', 'SERVICE_OFFER', 'LIMITED_PERIOD', 'SPECIAL_PROMOTIONAL')"
)


def upgrade() -> None:
    with op.batch_alter_table("seller_profiles") as batch_op:
        batch_op.add_column(
            sa.Column(
                "is_demo_showcase",
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False,
            )
        )
    op.create_index(
        op.f("ix_seller_profiles_is_demo_showcase"),
        "seller_profiles",
        ["is_demo_showcase"],
        unique=False,
    )

    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.add_column(
            sa.Column(
                "offer_format",
                sa.String(length=32),
                server_default="FIXED_VALUE_COUPON",
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "discount_badge_text",
                sa.String(length=48),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "is_sample_showcase",
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            "ck_coupon_listings_offer_format_valid",
            _OFFER_FORMAT_CK,
        )

    op.create_index(
        op.f("ix_coupon_listings_offer_format"),
        "coupon_listings",
        ["offer_format"],
        unique=False,
    )
    op.create_index(
        op.f("ix_coupon_listings_is_sample_showcase"),
        "coupon_listings",
        ["is_sample_showcase"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_coupon_listings_is_sample_showcase"), table_name="coupon_listings")
    op.drop_index(op.f("ix_coupon_listings_offer_format"), table_name="coupon_listings")

    with op.batch_alter_table("coupon_listings") as batch_op:
        batch_op.drop_constraint("ck_coupon_listings_offer_format_valid", type_="check")
        batch_op.drop_column("is_sample_showcase")
        batch_op.drop_column("discount_badge_text")
        batch_op.drop_column("offer_format")

    op.drop_index(op.f("ix_seller_profiles_is_demo_showcase"), table_name="seller_profiles")
    with op.batch_alter_table("seller_profiles") as batch_op:
        batch_op.drop_column("is_demo_showcase")
