"""Ensure attr_revoke only contains supported extra-attribute keys.

Revision ID: 20261103_10
Revises: 20261103_09
Create Date: 2026-11-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261103_10"
down_revision: Union[str, None] = "20261103_09"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Reject invalid revocation keys before adding the database check."""
    connection = op.get_bind()
    invalid_count = connection.execute(
        sa.text(
            "SELECT COUNT(*) FROM attr_revoke "
            "WHERE attr_key NOT IN ('proj', 'secret')"
        )
    ).scalar_one()
    if invalid_count:
        raise RuntimeError(
            "attr_revoke contains unsupported attr_key values"
        )

    checks = {
        constraint["name"]
        for constraint in sa.inspect(connection).get_check_constraints(
            "attr_revoke"
        )
    }
    if "ck_attr_revoke_key" not in checks:
        op.create_check_constraint(
            "ck_attr_revoke_key",
            "attr_revoke",
            "attr_key IN ('proj', 'secret')",
        )


def downgrade() -> None:
    """Remove the revocation-key check constraint when present."""
    checks = {
        constraint["name"]
        for constraint in sa.inspect(op.get_bind()).get_check_constraints(
            "attr_revoke"
        )
    }
    if "ck_attr_revoke_key" in checks:
        op.drop_constraint(
            "ck_attr_revoke_key",
            "attr_revoke",
            type_="check",
        )
