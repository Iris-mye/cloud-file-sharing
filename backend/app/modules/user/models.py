from datetime import datetime
from enum import Enum

from sqlalchemy import BigInteger, Boolean, DateTime, Enum as SqlEnum, Integer, String, func
from sqlalchemy.dialects.mysql import LONGBLOB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import LargeBinary

from app.core.database import Base
from app.models.user_extra_attribute import UserExtraAttribute


class SystemRole(str, Enum):
    """System permission role, separate from the ABE role attribute."""

    USER = "USER"
    ADMIN = "ADMIN"


class User(Base):
    """Persistent user and access-policy attributes."""

    __tablename__ = "user"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(60), nullable=False)
    department: Mapped[str] = mapped_column(String(50), nullable=False)
    rank: Mapped[str] = mapped_column("rank", String(50), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    abe_private_key: Mapped[bytes | None] = mapped_column(
        LargeBinary().with_variant(LONGBLOB(), "mysql"),
        nullable=True,
        comment="Charm-Crypto CP-ABE 用户私钥 sk",
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )
    extra_attributes: Mapped[list[UserExtraAttribute]] = relationship(
        UserExtraAttribute,
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    system_role: Mapped[SystemRole] = mapped_column(
        SqlEnum(
            SystemRole,
            native_enum=False,
            values_callable=lambda roles: [role.value for role in roles],
            length=10,
        ),
        nullable=False,
        default=SystemRole.USER,
        server_default=SystemRole.USER.value,
    )
    create_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    @property
    def status(self) -> str:
        """Return the administrator-facing account status."""
        return "ENABLED" if self.is_enabled else "DISABLED"
