from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SystemAttribute(Base):
    """Administrator-managed CP-ABE attribute dictionary."""

    __tablename__ = "system_attribute"
    __table_args__ = (
        UniqueConstraint(
            "attribute_type",
            "attribute_value",
            name="uk_system_attribute_type_value",
        ),
        Index("idx_system_attribute_type", "attribute_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attribute_type: Mapped[str] = mapped_column(String(20), nullable=False)
    attribute_value: Mapped[str] = mapped_column(String(50), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
