from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserExtraAttribute(Base):
    """Temporary project or secrecy label assigned to a user."""

    __tablename__ = "user_ext_attr"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "attr_key",
            "attr_value",
            name="uk_user_ext_attr_pair",
        ),
        Index("idx_user_ext_attr_user", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
    )
    attr_key: Mapped[str] = mapped_column(String(20), nullable=False)
    attr_value: Mapped[str] = mapped_column(String(50), nullable=False)
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    user = relationship("User", back_populates="extra_attributes")
