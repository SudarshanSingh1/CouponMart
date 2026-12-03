"""add_payment_celebration_and_payment_audit_fields

Revision ID: b2f7c9e4d103
Revises: 4e8b2c1a9f04
Create Date: 2026-12-02 03:20:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2f7c9e4d103"
down_revision: Union[str, Sequence[str], None] = "4e8b2c1a9f04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()

    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(
            sa.Column("celebration_seen_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("celebration_completed_at", sa.DateTime(timezone=True), nullable=True)
        )

    # Mark pre-existing settled orders as already seen so revisiting old orders does not replay
    bind.execute(
        sa.text(
            "UPDATE orders "
            "SET celebration_seen_at = COALESCE(paid_at, updated_at, created_at) "
            "WHERE order_status IN ('PAID', 'COMPLETED') AND celebration_seen_at IS NULL"
        )
    )

    with op.batch_alter_table("payment_records") as batch_op:
        batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("captured_at", sa.DateTime(timezone=True), nullable=True))

    bind.execute(
        sa.text(
            "UPDATE payment_records "
            "SET user_id = (SELECT buyer_id FROM orders WHERE orders.id = payment_records.order_id)"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE payment_records "
            "SET captured_at = COALESCE(verified_at, updated_at, created_at) "
            "WHERE payment_status = 'CAPTURED' AND captured_at IS NULL"
        )
    )

    with op.batch_alter_table("payment_records") as batch_op:
        batch_op.alter_column("user_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            "fk_payment_records_user_id_users",
            "users",
            ["user_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    op.create_index(
        op.f("ix_payment_records_user_id"), "payment_records", ["user_id"], unique=False
    )
    op.drop_index(op.f("ix_payment_records_provider_payment_id"), table_name="payment_records")
    op.create_index(
        "uq_payment_records_provider_payment_id",
        "payment_records",
        ["provider_payment_id"],
        unique=True,
        postgresql_where=sa.text("provider_payment_id IS NOT NULL"),
        sqlite_where=sa.text("provider_payment_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_payment_records_provider_payment_id", table_name="payment_records")
    op.create_index(
        op.f("ix_payment_records_provider_payment_id"),
        "payment_records",
        ["provider_payment_id"],
        unique=False,
    )
    op.drop_index(op.f("ix_payment_records_user_id"), table_name="payment_records")

    with op.batch_alter_table("payment_records") as batch_op:
        batch_op.drop_constraint("fk_payment_records_user_id_users", type_="foreignkey")
        batch_op.drop_column("captured_at")
        batch_op.drop_column("user_id")

    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_column("celebration_completed_at")
        batch_op.drop_column("celebration_seen_at")
