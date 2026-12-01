"""Add temporary extra attributes and restrict revocations.

Revision ID: 20261102_05
Revises: 20261102_04
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261102_05"
down_revision: Union[str, None] = "20261102_04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create extra-attribute assignments and enforce proj/secret revocation."""
    connection = op.get_bind()
    tables = set(sa.inspect(connection).get_table_names())
    if "user_extra_attribute" not in tables:
        op.create_table(
            "user_extra_attribute",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.BigInteger(), nullable=False),
            sa.Column("attr_key", sa.String(length=20), nullable=False),
            sa.Column("attr_value", sa.String(length=50), nullable=False),
            sa.Column(
                "create_time",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.ForeignKeyConstraint(
                ["user_id"],
                ["user.id"],
                name="fk_user_extra_attribute_user",
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id",
                "attr_key",
                "attr_value",
                name="uk_user_extra_attribute_pair",
            ),
        )
        op.create_index(
            "idx_user_extra_attribute_user",
            "user_extra_attribute",
            ["user_id"],
        )

    op.execute(
        "DELETE FROM user_attribute_revoke "
        "WHERE attr_key NOT IN ('proj', 'secret')"
    )
    check_constraints = {
        constraint["name"]
        for constraint in sa.inspect(connection).get_check_constraints(
            "user_attribute_revoke"
        )
    }
    if "ck_user_attribute_revoke_key" not in check_constraints:
        op.create_check_constraint(
            "ck_user_attribute_revoke_key",
            "user_attribute_revoke",
            "attr_key IN ('proj', 'secret')",
        )

    dictionary = sa.table(
        "system_attribute",
        sa.column("attribute_type", sa.String()),
        sa.column("attribute_value", sa.String()),
        sa.column("is_enabled", sa.Boolean()),
    )
    defaults = {
        "proj": ["自研A项目", "自研B项目", "联合项目"],
        "secret": ["一级保密", "二级保密", "内部公开"],
    }
    existing = {
        (row[0], row[1])
        for row in connection.execute(
            sa.text(
                "SELECT attribute_type, attribute_value FROM system_attribute "
                "WHERE attribute_type IN ('proj', 'secret')"
            )
        )
    }
    rows = [
        {
            "attribute_type": attr_type,
            "attribute_value": value,
            "is_enabled": True,
        }
        for attr_type, values in defaults.items()
        for value in values
        if (attr_type, value) not in existing
    ]
    if rows:
        op.bulk_insert(dictionary, rows)


def downgrade() -> None:
    """Remove temporary attribute assignments and key restriction."""
    op.drop_constraint(
        "ck_user_attribute_revoke_key",
        "user_attribute_revoke",
        type_="check",
    )
    op.drop_index("idx_user_extra_attribute_user", table_name="user_extra_attribute")
    op.drop_table("user_extra_attribute")
