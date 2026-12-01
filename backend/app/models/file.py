from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FileRecord(Base):
    """Encrypted file metadata persisted in MySQL."""

    __tablename__ = "file"
    __table_args__ = (
        Index("idx_file_upload_uid", "upload_uid"),
        Index("idx_file_upload_time", "upload_time"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    minio_object_name: Mapped[str] = mapped_column(String(512), nullable=False)
    minio_bucket: Mapped[str] = mapped_column(String(100), nullable=False)
    cipher_aes_key: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    access_policy: Mapped[str] = mapped_column(Text, nullable=False)
    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
        server_default="0",
    )
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )
    upload_uid: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
    )
    upload_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
