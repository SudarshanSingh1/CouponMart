"""add_auth_schema

Revision ID: 1a239b2e97f6
Revises: c3f61bea163e
Create Date: 2026-11-27 01:45:50.662143

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1a239b2e97f6"
down_revision: Union[str, Sequence[str], None] = "c3f61bea163e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_ROLE_SEED = [
    ("BUYER", "Default marketplace buyer account"),
    ("SELLER", "Verified seller account with buyer capabilities"),
    ("ADMIN", "Platform administrator"),
    ("SUPER_ADMIN", "Highest-privilege platform super administrator"),
]


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "name IN ('BUYER', 'SELLER', 'ADMIN', 'SUPER_ADMIN')",
            name="ck_roles_name_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_roles_id"), "roles", ["id"], unique=False)
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)

    roles_table = sa.table(
        "roles",
        sa.column("name", sa.String),
        sa.column("description", sa.String),
    )
    op.bulk_insert(
        roles_table,
        [{"name": name, "description": desc} for name, desc in _ROLE_SEED],
    )

    op.create_table(
        "user_roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by", sa.Integer(), nullable=True),
        sa.Column("assignment_reason", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["assigned_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_id_role_id"),
    )
    op.create_index(op.f("ix_user_roles_id"), "user_roles", ["id"], unique=False)
    op.create_index(op.f("ix_user_roles_role_id"), "user_roles", ["role_id"], unique=False)
    op.create_index(op.f("ix_user_roles_user_id"), "user_roles", ["user_id"], unique=False)

    # Extend existing users table cleanly with safe migration for any pre-existing rows
    op.add_column(
        "users",
        sa.Column("full_name", sa.String(length=150), server_default="", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(length=255), server_default="!", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("is_email_verified", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "account_status",
            sa.String(length=32),
            server_default="PENDING_VERIFICATION",
            nullable=False,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Normalize existing emails and preserve legacy active/superuser state if any rows exist
    bind.execute(sa.text("UPDATE users SET email = lower(trim(email))"))
    bind.execute(
        sa.text(
            "UPDATE users SET created_at = COALESCE(created_at, CURRENT_TIMESTAMP), "
            "updated_at = COALESCE(updated_at, CURRENT_TIMESTAMP)"
        )
    )
    bind.execute(sa.text("UPDATE users SET account_status = 'DISABLED' WHERE is_active IS FALSE"))
    bind.execute(
        sa.text(
            "INSERT INTO user_roles (user_id, role_id, assignment_reason) "
            "SELECT u.id, r.id, 'Migrated from legacy is_superuser flag' "
            "FROM users u JOIN roles r ON r.name = 'SUPER_ADMIN' "
            "WHERE u.is_superuser IS TRUE"
        )
    )
    bind.execute(
        sa.text(
            "INSERT INTO user_roles (user_id, role_id, assignment_reason) "
            "SELECT u.id, r.id, 'Default BUYER role migration' "
            "FROM users u JOIN roles r ON r.name = 'BUYER' "
            "WHERE u.is_superuser IS NOT TRUE"
        )
    )

    with op.batch_alter_table("users", schema=None) as batch_op:
        if is_postgres:
            batch_op.alter_column(
                "email",
                existing_type=sa.String(),
                type_=sa.String(length=320),
                nullable=False,
            )
            batch_op.alter_column("full_name", server_default=None)
            batch_op.alter_column("password_hash", server_default=None)
        batch_op.alter_column(
            "created_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        )
        batch_op.alter_column(
            "updated_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        )
        batch_op.drop_column("is_active")
        batch_op.drop_column("is_superuser")
        batch_op.create_check_constraint("ck_users_email_lowercase", "email = lower(email)")
        batch_op.create_check_constraint(
            "ck_users_account_status_valid",
            "account_status IN ('PENDING_VERIFICATION', 'ACTIVE', 'SUSPENDED', 'DISABLED')",
        )
        batch_op.create_index("ix_users_account_status", ["account_status"], unique=False)

    op.create_table(
        "email_verification_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=128), nullable=False),
        sa.Column("code_salt", sa.String(length=64), nullable=False),
        sa.Column(
            "purpose",
            sa.String(length=40),
            server_default="EMAIL_VERIFICATION",
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default="5", nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requested_ip", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_email_codes_attempts_non_negative"),
        sa.CheckConstraint("max_attempts > 0", name="ck_email_codes_max_attempts_positive"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_email_verification_codes_id"),
        "email_verification_codes",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_email_verification_codes_user_id"),
        "email_verification_codes",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_email_verification_codes_expires_at"),
        "email_verification_codes",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_email_verification_codes_created_at"),
        "email_verification_codes",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_email_codes_user_purpose_created",
        "email_verification_codes",
        ["user_id", "purpose", "created_at"],
        unique=False,
    )
    op.create_index(
        "uq_active_email_code_per_user_purpose",
        "email_verification_codes",
        ["user_id", "purpose"],
        unique=True,
        postgresql_where=sa.text("consumed_at IS NULL AND invalidated_at IS NULL"),
        sqlite_where=sa.text("consumed_at IS NULL AND invalidated_at IS NULL"),
    )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_family_id", sa.String(length=36), nullable=False),
        sa.Column("refresh_token_hash", sa.String(length=128), nullable=False),
        sa.Column("remember_me", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=64), nullable=True),
        sa.Column("replaced_by_session_id", sa.String(length=36), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auth_sessions_id"), "auth_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_auth_sessions_user_id"), "auth_sessions", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_auth_sessions_token_family_id"),
        "auth_sessions",
        ["token_family_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_sessions_refresh_token_hash"),
        "auth_sessions",
        ["refresh_token_hash"],
        unique=True,
    )
    op.create_index(
        op.f("ix_auth_sessions_expires_at"),
        "auth_sessions",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_auth_sessions_user_revoked",
        "auth_sessions",
        ["user_id", "revoked_at"],
        unique=False,
    )

    op.create_table(
        "auth_audit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "outcome IN ('SUCCESS', 'FAILURE', 'DENIED')",
            name="ck_auth_audit_outcome_valid",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_auth_audit_events_id"), "auth_audit_events", ["id"], unique=False)
    op.create_index(
        op.f("ix_auth_audit_events_user_id"),
        "auth_audit_events",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_email"),
        "auth_audit_events",
        ["email"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_event_type"),
        "auth_audit_events",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_created_at"),
        "auth_audit_events",
        ["created_at"],
        unique=False,
    )

    op.create_table(
        "rate_limit_buckets",
        sa.Column("bucket_key", sa.String(length=191), nullable=False),
        sa.Column("count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("window_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("bucket_key"),
    )
    op.create_index(
        op.f("ix_rate_limit_buckets_window_expires_at"),
        "rate_limit_buckets",
        ["window_expires_at"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    op.drop_index(op.f("ix_rate_limit_buckets_window_expires_at"), table_name="rate_limit_buckets")
    op.drop_table("rate_limit_buckets")

    op.drop_index(op.f("ix_auth_audit_events_created_at"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_event_type"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_email"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_user_id"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_id"), table_name="auth_audit_events")
    op.drop_table("auth_audit_events")

    op.drop_index("ix_auth_sessions_user_revoked", table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_expires_at"), table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_refresh_token_hash"), table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_token_family_id"), table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_user_id"), table_name="auth_sessions")
    op.drop_index(op.f("ix_auth_sessions_id"), table_name="auth_sessions")
    op.drop_table("auth_sessions")

    op.drop_index("uq_active_email_code_per_user_purpose", table_name="email_verification_codes")
    op.drop_index("ix_email_codes_user_purpose_created", table_name="email_verification_codes")
    op.drop_index(
        op.f("ix_email_verification_codes_created_at"),
        table_name="email_verification_codes",
    )
    op.drop_index(
        op.f("ix_email_verification_codes_expires_at"),
        table_name="email_verification_codes",
    )
    op.drop_index(
        op.f("ix_email_verification_codes_user_id"),
        table_name="email_verification_codes",
    )
    op.drop_index(op.f("ix_email_verification_codes_id"), table_name="email_verification_codes")
    op.drop_table("email_verification_codes")

    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("is_superuser", sa.Boolean(), server_default=sa.false(), nullable=True),
    )
    bind.execute(
        sa.text(
            "UPDATE users SET is_active = CASE WHEN account_status IN ('SUSPENDED', 'DISABLED') "
            "THEN FALSE ELSE TRUE END"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE users SET is_superuser = TRUE WHERE id IN ("
            "SELECT ur.user_id FROM user_roles ur JOIN roles r ON r.id = ur.role_id "
            "WHERE r.name = 'SUPER_ADMIN'"
            ")"
        )
    )

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index("ix_users_account_status")
        batch_op.drop_constraint("ck_users_account_status_valid", type_="check")
        batch_op.drop_constraint("ck_users_email_lowercase", type_="check")
        batch_op.drop_column("last_login_at")
        batch_op.drop_column("updated_at")
        batch_op.drop_column("created_at")
        batch_op.drop_column("account_status")
        batch_op.drop_column("email_verified_at")
        batch_op.drop_column("is_email_verified")
        batch_op.drop_column("password_hash")
        batch_op.drop_column("full_name")
        if is_postgres:
            batch_op.alter_column("email", existing_type=sa.String(length=320), type_=sa.String())

    op.drop_index(op.f("ix_user_roles_user_id"), table_name="user_roles")
    op.drop_index(op.f("ix_user_roles_role_id"), table_name="user_roles")
    op.drop_index(op.f("ix_user_roles_id"), table_name="user_roles")
    op.drop_table("user_roles")

    op.drop_index(op.f("ix_roles_name"), table_name="roles")
    op.drop_index(op.f("ix_roles_id"), table_name="roles")
    op.drop_table("roles")
