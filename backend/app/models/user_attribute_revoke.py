from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AttributeRevoke(Base):
    """Application-layer attribute revocation record."""

    __tablename__ = "attr_revoke"
    __table_args__ = (
        UniqueConstraint(
            "uid",
            "attr_key",
            "attr_value",
            name="uk_attr_revoke_pair",
        ),
        Index("idx_attr_revoke_uid_is_revoked", "uid", "is_revoked"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    uid: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
    )
    attr_key: Mapped[str] = mapped_column(String(32), nullable=False)
    attr_value: Mapped[str] = mapped_column(String(50), nullable=False)
    revoke_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    revoke_admin_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    client_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    is_revoked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )
