"""Rename user extra attribute table to user_ext_attr.

Revision ID: 20261103_08
Revises: 20261103_07
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261103_08"
down_revision: Union[str, None] = "20261103_07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename the intermediate table without changing assignment data."""
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "user_extra_attribute" in tables:
        op.rename_table("user_extra_attribute", "user_ext_attr")

    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("user_ext_attr")}
    if "idx_user_ext_attr_user" not in indexes:
        op.create_index("idx_user_ext_attr_user", "user_ext_attr", ["user_id"])

    uniques = {
        constraint["name"]
        for constraint in sa.inspect(op.get_bind()).get_unique_constraints("user_ext_attr")
    }
    if "uk_user_extra_attribute_pair" in uniques:
        op.drop_constraint(
            "uk_user_extra_attribute_pair",
            "user_ext_attr",
            type_="unique",
        )
    if "uk_user_ext_attr_pair" not in uniques:
        op.create_unique_constraint(
            "uk_user_ext_attr_pair",
            "user_ext_attr",
            ["user_id", "attr_key", "attr_value"],
        )

    indexes = {
        index["name"]
        for index in sa.inspect(op.get_bind()).get_indexes("user_ext_attr")
    }
    if "idx_user_extra_attribute_user" in indexes:
        op.drop_index("idx_user_extra_attribute_user", table_name="user_ext_attr")


def downgrade() -> None:
    """Restore the prior intermediate table name."""
    op.rename_table("user_ext_attr", "user_extra_attribute")
