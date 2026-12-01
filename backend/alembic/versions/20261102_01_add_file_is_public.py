"""Create the base schema and add the public-file marker.

Revision ID: 20261102_01
Revises:
Create Date: 2026-11-02
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261102_01"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the schema required by later incremental migrations."""
    connection = op.get_bind()
    tables = set(sa.inspect(connection).get_table_names())

    if "user" not in tables:
        op.create_table(
            "user",
            sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("username", sa.String(length=50), nullable=False),
            sa.Column("password", sa.String(length=60), nullable=False),
            sa.Column("department", sa.String(length=50), nullable=False),
            sa.Column("rank", sa.String(length=50), nullable=False),
            sa.Column("role", sa.String(length=50), nullable=False),
            sa.Column(
                "system_role",
                sa.String(length=10),
                nullable=False,
                server_default=sa.text("'USER'"),
            ),
            sa.Column(
                "create_time",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("username", name="uk_user_username"),
        )

    if "file" not in tables:
        op.create_table(
            "file",
            sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("file_name", sa.String(length=255), nullable=False),
            sa.Column("minio_object_name", sa.String(length=512), nullable=False),
            sa.Column("minio_bucket", sa.String(length=100), nullable=False),
            sa.Column("cipher_aes_key", sa.LargeBinary(), nullable=False),
            sa.Column("access_policy", sa.Text(), nullable=False),
            sa.Column("upload_uid", sa.BigInteger(), nullable=False),
            sa.Column(
                "upload_time",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.ForeignKeyConstraint(
                ["upload_uid"],
                ["user.id"],
                name="fk_file_upload_uid",
                ondelete="RESTRICT",
            ),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("idx_file_upload_uid", "file", ["upload_uid"])
        op.create_index("idx_file_upload_time", "file", ["upload_time"])

    if "operation_log" not in tables:
        op.create_table(
            "operation_log",
            sa.Column("log_id", sa.BigInteger(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.BigInteger(), nullable=False),
            sa.Column("username", sa.String(length=50), nullable=False),
            sa.Column("operation_type", sa.String(length=32), nullable=False),
            sa.Column("target_id", sa.BigInteger(), nullable=True),
            sa.Column(
                "operation_time",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column("client_ip", sa.String(length=45), nullable=True),
            sa.Column("remark", sa.String(length=255), nullable=True),
            sa.PrimaryKeyConstraint("log_id"),
        )
        op.create_index(
            "idx_operation_log_user_id",
            "operation_log",
            ["user_id"],
        )
        op.create_index(
            "idx_operation_log_operation_time",
            "operation_log",
            ["operation_time"],
        )

    columns = {
        column["name"]
        for column in sa.inspect(connection).get_columns("file")
    }
    if "is_public" not in columns:
        op.add_column(
            "file",
            sa.Column(
                "is_public",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("0"),
                comment="无属性访问限制文件标记",
            ),
        )


def downgrade() -> None:
    """Drop all tables created by the baseline migration."""
    op.drop_index(
        "idx_operation_log_operation_time",
        table_name="operation_log",
    )
    op.drop_index("idx_operation_log_user_id", table_name="operation_log")
    op.drop_table("operation_log")
    op.drop_index("idx_file_upload_time", table_name="file")
    op.drop_index("idx_file_upload_uid", table_name="file")
    op.drop_table("file")
    op.drop_table("user")
