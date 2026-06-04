"""add auth and users with legacy owner

Revision ID: a1f0d1b8c3f4
Revises: 60986c2c2e1f
Create Date: 2026-04-22 12:30:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import text

# revision identifiers, used by Alembic.
revision = "a1f0d1b8c3f4"
down_revision = "b2c1d2e3f4a5"
branch_labels = None
depends_on = None


def upgrade():
    # 1) users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("password_salt", sa.Text(), nullable=True),
        sa.Column("yandex_id", sa.String(length=255), nullable=True),
        sa.Column("vk_id", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_phone", "users", ["phone"], unique=True)
    op.create_index("ix_users_yandex_id", "users", ["yandex_id"], unique=True)
    op.create_index("ix_users_vk_id", "users", ["vk_id"], unique=True)

    # 2) auth_tokens
    op.create_table(
        "auth_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_type", sa.String(length=20), nullable=False),
        sa.Column("jti", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_auth_tokens_user_id_users",
            ondelete="CASCADE",
        ),
    )

    op.create_index("ix_auth_tokens_user_id", "auth_tokens", ["user_id"], unique=False)
    op.create_index(
        "ix_auth_tokens_token_type", "auth_tokens", ["token_type"], unique=False
    )
    op.create_index("ix_auth_tokens_jti", "auth_tokens", ["jti"], unique=True)
    op.create_index(
        "ix_auth_tokens_token_hash", "auth_tokens", ["token_hash"], unique=True
    )
    op.create_index(
        "ix_auth_tokens_expires_at", "auth_tokens", ["expires_at"], unique=False
    )

    # 3) owner_id as nullable first
    op.add_column("items", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index("ix_items_owner_id", "items", ["owner_id"], unique=False)
    op.create_foreign_key(
        "fk_items_owner_id_users",
        "items",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.add_column("holidays", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index("ix_holidays_owner_id", "holidays", ["owner_id"], unique=False)
    op.create_foreign_key(
        "fk_holidays_owner_id_users",
        "holidays",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )

    conn = op.get_bind()

    # 4) create legacy user
    # email сделан уникальным, поэтому берём техническое значение
    legacy_user_id = conn.execute(text("""
            INSERT INTO users (
                email,
                phone,
                password_hash,
                password_salt,
                yandex_id,
                vk_id,
                created_at,
                updated_at,
                deleted_at
            )
            VALUES (
                'legacy-owner@local.invalid',
                NULL,
                NULL,
                NULL,
                NULL,
                NULL,
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP,
                NULL
            )
            RETURNING id
            """)).scalar_one()

    # 5) assign all old rows to legacy user
    conn.execute(
        text("""
            UPDATE items
            SET owner_id = :legacy_user_id
            WHERE owner_id IS NULL
            """),
        {"legacy_user_id": legacy_user_id},
    )

    conn.execute(
        text("""
            UPDATE holidays
            SET owner_id = :legacy_user_id
            WHERE owner_id IS NULL
            """),
        {"legacy_user_id": legacy_user_id},
    )

    # 6) drop old unique constraint/index by name on items if it exists
    conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = 'items_name_key'
                ) THEN
                    ALTER TABLE items DROP CONSTRAINT items_name_key;
                END IF;
            END
            $$;
            """))

    conn.execute(text("DROP INDEX IF EXISTS ix_items_name;"))

    # 7) create new partial unique index: one active name per owner
    conn.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS ix_items_owner_active_name_unique
            ON items (owner_id, name)
            WHERE deleted_at IS NULL;
            """))

    # 8) now safe to make owner_id NOT NULL
    op.alter_column("items", "owner_id", nullable=False)
    op.alter_column("holidays", "owner_id", nullable=False)


def downgrade():
    op.drop_index("ix_items_owner_active_name_unique", table_name="items")

    op.drop_constraint("fk_holidays_owner_id_users", "holidays", type_="foreignkey")
    op.drop_index("ix_holidays_owner_id", table_name="holidays")
    op.drop_column("holidays", "owner_id")

    op.drop_constraint("fk_items_owner_id_users", "items", type_="foreignkey")
    op.drop_index("ix_items_owner_id", table_name="items")
    op.drop_column("items", "owner_id")

    op.drop_index("ix_auth_tokens_expires_at", table_name="auth_tokens")
    op.drop_index("ix_auth_tokens_token_hash", table_name="auth_tokens")
    op.drop_index("ix_auth_tokens_jti", table_name="auth_tokens")
    op.drop_index("ix_auth_tokens_token_type", table_name="auth_tokens")
    op.drop_index("ix_auth_tokens_user_id", table_name="auth_tokens")
    op.drop_table("auth_tokens")

    op.drop_index("ix_users_vk_id", table_name="users")
    op.drop_index("ix_users_yandex_id", table_name="users")
    op.drop_index("ix_users_phone", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")