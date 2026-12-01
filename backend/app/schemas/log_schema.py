from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class OperationType(str, Enum):
    """Audit event types written by business services."""

    UPLOAD = "UPLOAD"
    DOWNLOAD = "DOWNLOAD"
    ADMIN_EDIT_ATTR = "ADMIN_EDIT_ATTR"
    ADMIN_DELETE_FILE = "ADMIN_DELETE_FILE"
    ADMIN_REVOKE_ATTR = "ADMIN_REVOKE_ATTR"
    ADMIN_RESTORE_ATTR = "ADMIN_RESTORE_ATTR"
    ADMIN_EDIT_EXTRA_ATTR = "ADMIN_EDIT_EXTRA_ATTR"
    ADMIN_ENABLE_USER = "ADMIN_ENABLE_USER"
    ADMIN_DISABLE_USER = "ADMIN_DISABLE_USER"
    KEY_GENERATE = "KEY_GENERATE"


class AuditLogResponse(BaseModel):
    """Safe operation-log fields returned to API clients."""

    model_config = ConfigDict(from_attributes=True)

    log_id: int
    user_id: int
    username: str
    operation_type: str
    target_id: int | None
    operation_time: datetime
    client_ip: str | None
    remark: str | None
