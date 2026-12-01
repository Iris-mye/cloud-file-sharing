"""Add the user CP-ABE private key column.

Revision ID: 20261103_09
Revises: 20261103_08
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision: str = "20261103_09"
down_revision: Union[str, None] = "20261103_08"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the nullable private-key column when it is missing."""
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("user")
    }
    if "abe_private_key" not in columns:
        op.add_column(
            "user",
            sa.Column(
                "abe_private_key",
                mysql.LONGBLOB(),
                nullable=True,
                comment="Charm-Crypto CP-ABE 用户私钥 sk",
            ),
        )


def downgrade() -> None:
    """Remove the user private-key column when present."""
    columns = {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("user")
    }
    if "abe_private_key" in columns:
        op.drop_column("user", "abe_private_key")
