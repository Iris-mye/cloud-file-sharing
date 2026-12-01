import logging
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.log import OperationLog
from app.modules.user.models import User
from app.schemas.log_schema import OperationType

logger = logging.getLogger(__name__)


class LogService:
    """Write best-effort audit records and query safe log data."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def record(
        actor: User,
        operation_type: OperationType,
        target_id: int | None = None,
        client_ip: str | None = None,
        remark: str | None = None,
    ) -> None:
        """Write an audit event without affecting the completed business action."""
        audit_db = SessionLocal()
        try:
            audit_log = OperationLog(
                user_id=actor.id,
                username=actor.username,
                operation_type=operation_type.value,
                target_id=target_id,
                client_ip=normalize_client_ip(client_ip),
                remark=normalize_remark(remark),
            )
            audit_db.add(audit_log)
            audit_db.commit()
        except Exception:
            # 业务优先：日志失败只回滚日志会话，不回滚已完成的业务结果。
            audit_db.rollback()
            logger.warning("Audit log write failed")
        finally:
            audit_db.close()

    def list_own(self, user_id: int) -> Sequence[OperationLog]:
        """Return only the current user's audit records."""
        statement = (
            select(OperationLog)
            .where(OperationLog.user_id == user_id)
            .order_by(OperationLog.operation_time.desc(), OperationLog.log_id.desc())
        )
        return self._db.scalars(statement).all()

    def list_all(self) -> Sequence[OperationLog]:
        """Return all audit records for administrator traceability."""
        statement = select(OperationLog).order_by(
            OperationLog.operation_time.desc(),
            OperationLog.log_id.desc(),
        )
        return self._db.scalars(statement).all()


def normalize_client_ip(client_ip: str | None) -> str | None:
    """Keep client IP within the database column limit."""
    if not client_ip:
        return None
    return client_ip.strip()[:45] or None


def normalize_remark(remark: str | None) -> str | None:
    """Keep audit remarks concise and free of arbitrary large content."""
    if not remark:
        return None
    return remark.strip()[:255] or None
