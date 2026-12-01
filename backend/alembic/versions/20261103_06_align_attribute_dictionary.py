"""Align the default attribute dictionary with project definitions.

Revision ID: 20261103_06
Revises: 20261102_05
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261103_06"
down_revision: Union[str, None] = "20261102_05"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ATTRIBUTE_DEFAULTS = {
    "department": ["研发部", "运维部", "财务部", "人力资源部", "市场部", "信息中心"],
    "rank": ["实习生", "专员", "经理", "总监"],
    "role": ["项目成员", "项目负责人", "审计员", "系统管理员"],
    "proj": ["自研A项目", "自研B项目", "联合项目"],
    "secret": ["一级保密", "二级保密"],
}


def upgrade() -> None:
    """Enable configured values, add missing values, and soft-disable stale ones."""
    connection = op.get_bind()
    dictionary = sa.table(
        "system_attribute",
        sa.column("attribute_type", sa.String()),
        sa.column("attribute_value", sa.String()),
        sa.column("is_enabled", sa.Boolean()),
    )
    existing = {
        (row[0], row[1])
        for row in connection.execute(
            sa.text("SELECT attribute_type, attribute_value FROM system_attribute")
        )
    }
    rows = [
        {
            "attribute_type": attr_type,
            "attribute_value": value,
            "is_enabled": True,
        }
        for attr_type, values in ATTRIBUTE_DEFAULTS.items()
        for value in values
        if (attr_type, value) not in existing
    ]
    if rows:
        op.bulk_insert(dictionary, rows)

    for attr_type, values in ATTRIBUTE_DEFAULTS.items():
        placeholders = ", ".join(f":value_{index}" for index in range(len(values)))
        parameters = {
            f"value_{index}": value for index, value in enumerate(values)
        }
        connection.execute(
            sa.text(
                "UPDATE system_attribute SET is_enabled = 1 "
                f"WHERE attribute_type = :attr_type AND attribute_value IN ({placeholders})"
            ),
            {"attr_type": attr_type, **parameters},
        )

    op.execute(
        "UPDATE system_attribute SET is_enabled = 0 "
        "WHERE attribute_type = 'rank' AND attribute_value IN ('工程师', '主管')"
    )
    op.execute(
        "UPDATE system_attribute SET is_enabled = 0 "
        "WHERE attribute_type = 'secret' AND attribute_value = '内部公开'"
    )


def downgrade() -> None:
    """Keep the aligned dictionary; earlier migration owns table removal."""
    pass
