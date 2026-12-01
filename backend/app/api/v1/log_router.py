from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser
from app.api.v1.admin import require_admin
from app.core.database import get_db
from app.core.result import Result
from app.modules.user.models import User
from app.schemas.log_schema import AuditLogResponse
from app.service.log_service import LogService

router = APIRouter(prefix="/log", tags=["操作日志"])
DatabaseSession = Annotated[Session, Depends(get_db)]
AdminUser = Annotated[User, Depends(require_admin)]


@router.get(
    "/me",
    response_model=Result[list[AuditLogResponse]],
    summary="查询本人操作日志",
)
def list_my_logs(
    current_user: CurrentUser,
    db: DatabaseSession,
) -> Result[list[AuditLogResponse]]:
    records = LogService(db).list_own(current_user.id)
    return Result.success(
        [AuditLogResponse.model_validate(record) for record in records]
    )


@router.get(
    "/all",
    response_model=Result[list[AuditLogResponse]],
    summary="管理员查询全部操作日志",
)
def list_all_logs(
    _admin: AdminUser,
    db: DatabaseSession,
) -> Result[list[AuditLogResponse]]:
    records = LogService(db).list_all()
    return Result.success(
        [AuditLogResponse.model_validate(record) for record in records]
    )
