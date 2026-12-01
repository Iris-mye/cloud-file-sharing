from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class OperationLog(Base):
    """Persistent audit log for security-sensitive operations."""

    __tablename__ = "operation_log"
    __table_args__ = (
        Index("idx_operation_log_user_id", "user_id"),
        Index("idx_operation_log_operation_time", "operation_time"),
    )

    log_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[str] = mapped_column(String(50), nullable=False)
    operation_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    operation_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    client_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    remark: Mapped[str | None] = mapped_column(String(255), nullable=True)
