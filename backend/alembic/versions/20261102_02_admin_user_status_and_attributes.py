"""Add user status and system attribute dictionary.

Revision ID: 20261102_02
Revises: 20261102_01
Create Date: 2026-11-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261102_02"
down_revision: Union[str, None] = "20261102_01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add account status and initialize the supported attribute dictionary."""
    connection = op.get_bind()
    user_columns = {
        column["name"] for column in sa.inspect(connection).get_columns("user")
    }
    if "is_enabled" not in user_columns:
        op.add_column(
            "user",
            sa.Column(
                "is_enabled",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
                comment="账号启用状态",
            ),
        )

    tables = set(sa.inspect(connection).get_table_names())
    if "system_attribute" not in tables:
        op.create_table(
            "system_attribute",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("attribute_type", sa.String(length=20), nullable=False),
            sa.Column("attribute_value", sa.String(length=50), nullable=False),
            sa.Column(
                "is_enabled",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1"),
            ),
            sa.Column(
                "create_time",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "attribute_type",
                "attribute_value",
                name="uk_system_attribute_type_value",
            ),
        )
        op.create_index(
            "idx_system_attribute_type",
            "system_attribute",
            ["attribute_type"],
        )

    dictionary = sa.table(
        "system_attribute",
        sa.column("attribute_type", sa.String()),
        sa.column("attribute_value", sa.String()),
        sa.column("is_enabled", sa.Boolean()),
    )
    defaults = {
        "department": ["研发部", "运维部", "财务部", "人力资源部", "市场部", "信息中心"],
        "rank": ["实习生", "专员", "工程师", "主管", "经理", "总监"],
        "role": ["项目成员", "项目负责人", "审计员", "系统管理员"],
    }
    existing = {
        (row[0], row[1])
        for row in connection.execute(
            sa.text(
                "SELECT attribute_type, attribute_value FROM system_attribute"
            )
        )
    }
    rows = [
        {
            "attribute_type": attribute_type,
            "attribute_value": value,
            "is_enabled": True,
        }
        for attribute_type, values in defaults.items()
        for value in values
        if (attribute_type, value) not in existing
    ]
    if rows:
        op.bulk_insert(dictionary, rows)


def downgrade() -> None:
    """Remove user status and attribute dictionary data."""
    op.drop_table("system_attribute")
    op.drop_column("user", "is_enabled")
