"""Rename revocation table and align its public schema.

Revision ID: 20261103_07
Revises: 20261103_06
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261103_07"
down_revision: Union[str, None] = "20261103_06"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename the revocation table and expose the confirmed field names."""
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    tables = set(inspector.get_table_names())
    source_table = "user_attribute_revoke" if "user_attribute_revoke" in tables else "attr_revoke"

    checks = {
        check["name"]
        for check in inspector.get_check_constraints(source_table)
    }
    if "ck_user_attribute_revoke_key" in checks:
        op.drop_constraint(
            "ck_user_attribute_revoke_key",
            source_table,
            type_="check",
        )
    indexes = {index["name"] for index in inspector.get_indexes(source_table)}
    if "idx_user_attribute_revoke_user_status" in indexes:
        op.drop_index(
            "idx_user_attribute_revoke_user_status",
            table_name=source_table,
        )
    if source_table == "user_attribute_revoke":
        op.rename_table("user_attribute_revoke", "attr_revoke")

    columns = {
        column["name"] for column in sa.inspect(connection).get_columns("attr_revoke")
    }
    if "user_id" in columns:
        op.alter_column(
            "attr_revoke",
            "user_id",
            new_column_name="uid",
            existing_type=sa.BigInteger(),
            type_=sa.BigInteger(),
            existing_nullable=False,
        )
    if "status" in columns:
        op.alter_column(
            "attr_revoke",
            "status",
            new_column_name="is_revoked",
            existing_type=sa.SmallInteger(),
            type_=sa.Boolean(),
            existing_nullable=False,
            existing_server_default=sa.text("1"),
            server_default=sa.text("1"),
        )

    indexes = {
        index["name"] for index in sa.inspect(connection).get_indexes("attr_revoke")
    }
    if "idx_attr_revoke_uid_is_revoked" not in indexes:
        op.create_index(
            "idx_attr_revoke_uid_is_revoked",
            "attr_revoke",
            ["uid", "is_revoked"],
        )

    uniques = {
        constraint["name"]
        for constraint in sa.inspect(connection).get_unique_constraints("attr_revoke")
    }
    if "uk_user_attribute_revoke_pair" in uniques:
        op.drop_constraint(
            "uk_user_attribute_revoke_pair",
            "attr_revoke",
            type_="unique",
        )
    if "uk_attr_revoke_pair" not in uniques:
        op.create_unique_constraint(
            "uk_attr_revoke_pair",
            "attr_revoke",
            ["uid", "attr_key", "attr_value"],
        )

    columns = {
        column["name"] for column in sa.inspect(connection).get_columns("attr_revoke")
    }
    if "client_ip" not in columns:
        op.add_column(
            "attr_revoke",
            sa.Column("client_ip", sa.String(length=45), nullable=True),
        )

    checks = {
        check["name"]
        for check in sa.inspect(connection).get_check_constraints("attr_revoke")
    }
    if "ck_attr_revoke_key" not in checks:
        op.create_check_constraint(
            "ck_attr_revoke_key",
            "attr_revoke",
            "attr_key IN ('proj', 'secret')",
        )


def downgrade() -> None:
    """Restore the previous revocation table shape."""
    op.drop_constraint("ck_attr_revoke_key", "attr_revoke", type_="check")
    op.drop_index("idx_attr_revoke_uid_is_revoked", table_name="attr_revoke")
    op.drop_constraint("uk_attr_revoke_pair", "attr_revoke", type_="unique")
    op.drop_column("attr_revoke", "client_ip")
    op.alter_column(
        "attr_revoke",
        "is_revoked",
        new_column_name="status",
        existing_type=sa.Boolean(),
        type_=sa.SmallInteger(),
        existing_nullable=False,
        existing_server_default=sa.text("1"),
        server_default=sa.text("1"),
    )
    op.alter_column("attr_revoke", "uid", new_column_name="user_id")
    op.rename_table("attr_revoke", "user_attribute_revoke")
    op.create_unique_constraint(
        "uk_user_attribute_revoke_pair",
        "user_attribute_revoke",
        ["user_id", "attr_key", "attr_value"],
    )
    op.create_index(
        "idx_user_attribute_revoke_user_status",
        "user_attribute_revoke",
        ["user_id", "status"],
    )
    op.create_check_constraint(
        "ck_user_attribute_revoke_key",
        "user_attribute_revoke",
        "attr_key IN ('proj', 'secret')",
    )
