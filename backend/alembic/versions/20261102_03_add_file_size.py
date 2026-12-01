"""Add original file size for audit display.

Revision ID: 20261102_03
Revises: 20261102_02
Create Date: 2026-11-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261102_03"
down_revision: Union[str, None] = "20261102_02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Persist original plaintext size for new uploads."""
    connection = op.get_bind()
    columns = {column["name"] for column in sa.inspect(connection).get_columns("file")}
    if "file_size" not in columns:
        op.add_column(
            "file",
            sa.Column(
                "file_size",
                sa.BigInteger(),
                nullable=False,
                server_default=sa.text("0"),
                comment="原始文件大小（字节）",
            ),
        )


def downgrade() -> None:
    """Remove stored original file size."""
    connection = op.get_bind()
    columns = {column["name"] for column in sa.inspect(connection).get_columns("file")}
    if "file_size" in columns:
        op.drop_column("file", "file_size")
