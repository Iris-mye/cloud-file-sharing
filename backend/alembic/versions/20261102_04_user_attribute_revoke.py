"""Add application-layer user attribute revocations.

Revision ID: 20261102_04
Revises: 20261102_03
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision: str = "20261102_04"
down_revision: Union[str, None] = "20261102_03"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the soft-revocation table without changing cryptographic keys."""
    op.create_table(
        "user_attribute_revoke",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("attr_key", sa.String(length=32), nullable=False),
        sa.Column("attr_value", sa.String(length=50), nullable=False),
        sa.Column(
            "revoke_time",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("revoke_admin_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            mysql.TINYINT(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name="fk_user_attribute_revoke_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "attr_key",
            "attr_value",
            name="uk_user_attribute_revoke_pair",
        ),
    )
    op.create_index(
        "idx_user_attribute_revoke_user_status",
        "user_attribute_revoke",
        ["user_id", "status"],
    )


def downgrade() -> None:
    """Remove application-layer revocation records."""
    op.drop_index(
        "idx_user_attribute_revoke_user_status",
        table_name="user_attribute_revoke",
    )
    op.drop_table("user_attribute_revoke")
