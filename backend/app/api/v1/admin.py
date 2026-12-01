from typing import Annotated

from fastapi import APIRouter, Depends, Path as PathParameter, Query, Request
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser
from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.result import Result
from app.modules.user.models import SystemRole, User
from app.schemas.admin_schema import (
    AdminDeleteFileResponse,
    AdminUserStatusRequest,
    AdminFileResponse,
    AdminUserAttributeUpdateRequest,
    AdminUserResponse,
)
from app.service.admin_service import AdminFileNotFoundError, AdminService
from app.service.system_attribute_service import SystemAttributeService
from app.service.system_service import SystemService
from app.schemas.system_schema import (
    SystemAttributeCreateRequest,
    SystemAttributeResponse,
    SystemAttributeStatusRequest,
    SystemInfoResponse,
    MasterKeyResponse,
)
from app.schemas.revoke_schema import (
    AttributeRevokeCreateRequest,
    AttributeRevokeResponse,
)
from app.schemas.key_trace_schema import (
    PrivateKeyTraceRequest,
    PrivateKeyTraceResponse,
)
from app.service.revoke_service import AttributeRevocationService
from app.service.key_trace_service import KeyTraceService

router = APIRouter(prefix="/admin", tags=["管理员"])
DatabaseSession = Annotated[Session, Depends(get_db)]


class AdminPermissionDeniedError(AppException):
    """Raised when a normal user accesses administrator APIs."""

    def __init__(self) -> None:
        super().__init__(
            "权限不足，仅管理员可访问",
            status_code=403,
            code=40301,
        )


def require_admin(current_user: CurrentUser) -> User:
    """Allow access only for users whose system role is ADMIN."""
    if current_user.system_role != SystemRole.ADMIN:
        raise AdminPermissionDeniedError()
    return current_user


AdminCurrentUser = Annotated[User, Depends(require_admin)]


@router.get(
    "/system/init",
    response_model=Result[SystemInfoResponse],
    summary="查看CP-ABE系统初始化信息",
)
def get_system_initialization(
    _admin: AdminCurrentUser,
) -> Result[SystemInfoResponse]:
    return Result.success(SystemService().get_initialization_info())


@router.get(
    "/system/master-key",
    response_model=Result[MasterKeyResponse],
    summary="管理员显式查看主密钥MSK",
)
def reveal_master_key(
    _admin: AdminCurrentUser,
) -> Result[MasterKeyResponse]:
    return Result.success(SystemService().reveal_master_key())


@router.get(
    "/system/attributes",
    response_model=Result[list[SystemAttributeResponse]],
    summary="查询属性字典",
)
def list_system_attributes(
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[list[SystemAttributeResponse]]:
    records = SystemAttributeService(db).list_all()
    return Result.success(
        [SystemAttributeResponse.model_validate(record) for record in records]
    )


@router.post(
    "/system/attributes",
    response_model=Result[SystemAttributeResponse],
    summary="新增属性字典选项",
)
def create_system_attribute(
    request: SystemAttributeCreateRequest,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[SystemAttributeResponse]:
    record = SystemAttributeService(db).create(request)
    return Result.success(
        SystemAttributeResponse.model_validate(record),
        "属性选项已添加",
    )


@router.patch(
    "/system/attributes/{attribute_id}/status",
    response_model=Result[SystemAttributeResponse],
    summary="启用或禁用属性选项",
)
def update_system_attribute_status(
    attribute_id: Annotated[int, PathParameter(gt=0)],
    request: SystemAttributeStatusRequest,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[SystemAttributeResponse]:
    record = SystemAttributeService(db).set_enabled(
        attribute_id,
        request.is_enabled,
    )
    return Result.success(
        SystemAttributeResponse.model_validate(record),
        "属性选项状态已更新",
    )


@router.delete(
    "/system/attributes/{attribute_id}",
    response_model=Result[dict[str, int | bool]],
    summary="删除属性选项",
)
def delete_system_attribute(
    attribute_id: Annotated[int, PathParameter(gt=0)],
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[dict[str, int | bool]]:
    SystemAttributeService(db).delete(attribute_id)
    return Result.success({"attribute_id": attribute_id, "deleted": True})


@router.get(
    "/user/list",
    response_model=Result[list[AdminUserResponse]],
    summary="查询全部用户",
)
def list_all_users(
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[list[AdminUserResponse]]:
    service = AdminService(db)
    users = service.list_users()
    return Result.success(
        [service.to_admin_user_response(user) for user in users]
    )


@router.get(
    "/user/{user_id}/detail",
    response_model=Result[AdminUserResponse],
    summary="查询用户详情及相关有效属性",
)
def get_user_detail(
    user_id: Annotated[int, PathParameter(gt=0)],
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AdminUserResponse]:
    return Result.success(
        AdminService(db).get_user_detail(user_id),
    )


@router.put(
    "/user/attr",
    response_model=Result[AdminUserResponse],
    summary="修改用户属性并撤销旧属性权限",
)
def update_user_attributes(
    http_request: Request,
    update_request: AdminUserAttributeUpdateRequest,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AdminUserResponse]:
    service = AdminService(db)
    user = service.update_user_attributes(
        _admin,
        update_request,
        client_ip=client_ip(http_request),
    )
    return Result.success(
        service.to_admin_user_response(user),
        "用户属性已更新，CP-ABE私钥已重新生成",
    )


@router.patch(
    "/user/{user_id}/status",
    response_model=Result[AdminUserResponse],
    summary="启用或禁用用户",
)
def update_user_status(
    user_id: Annotated[int, PathParameter(gt=0)],
    request: AdminUserStatusRequest,
    http_request: Request,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AdminUserResponse]:
    service = AdminService(db)
    user = service.set_user_enabled(
        _admin,
        user_id,
        request.is_enabled,
        client_ip=client_ip(http_request),
    )
    return Result.success(
        service.to_admin_user_response(user),
        "用户状态已更新",
    )


@router.delete(
    "/user/{user_id}",
    response_model=Result[dict[str, int | bool]],
    summary="删除用户及其文件",
)
def delete_user(
    user_id: Annotated[int, PathParameter(gt=0)],
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[dict[str, int | bool]]:
    AdminService(db).delete_user(_admin, user_id)
    return Result.success({"user_id": user_id, "deleted": True}, "用户已删除")


@router.post(
    "/revoke/attr",
    response_model=Result[AttributeRevokeResponse],
    summary="新增用户属性撤销",
)
def revoke_user_attribute(
    request: AttributeRevokeCreateRequest,
    http_request: Request,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AttributeRevokeResponse]:
    record = AttributeRevocationService(db).revoke(
        _admin,
        request,
        client_ip=client_ip(http_request),
    )
    view = AttributeRevocationService(db).get_record_view(record.id)
    return Result.success(
        AttributeRevokeResponse.model_validate(view),
        "属性撤销成功",
    )


@router.get(
    "/revoke/list",
    response_model=Result[list[AttributeRevokeResponse]],
    summary="查询用户属性撤销记录",
)
def list_user_attribute_revocations(
    _admin: AdminCurrentUser,
    db: DatabaseSession,
    user_id: Annotated[int | None, Query(gt=0)] = None,
) -> Result[list[AttributeRevokeResponse]]:
    views = AttributeRevocationService(db).list_records(user_id)
    return Result.success(
        [AttributeRevokeResponse.model_validate(view) for view in views]
    )


@router.put(
    "/revoke/restore/{revoke_id}",
    response_model=Result[AttributeRevokeResponse],
    summary="恢复用户属性",
)
def restore_user_attribute(
    revoke_id: Annotated[int, PathParameter(gt=0)],
    http_request: Request,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AttributeRevokeResponse]:
    view = AttributeRevocationService(db).restore(
        _admin,
        revoke_id,
        client_ip=client_ip(http_request),
    )
    return Result.success(
        AttributeRevokeResponse.model_validate(view),
        "属性已恢复",
    )


@router.post(
    "/debug/key-trace",
    response_model=Result[PrivateKeyTraceResponse],
    summary="解析CP-ABE私钥追踪UID",
)
def trace_private_key(
    request: PrivateKeyTraceRequest,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[PrivateKeyTraceResponse]:
    return Result.success(
        KeyTraceService(db).trace_private_key(request.private_key),
    )


@router.get(
    "/file/list",
    response_model=Result[list[AdminFileResponse]],
    summary="查询全部文件记录",
)
def list_all_files(
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[list[AdminFileResponse]]:
    records = AdminService(db).list_files()
    return Result.success(
        [AdminFileResponse.model_validate(record) for record in records]
    )


@router.delete(
    "/file/{file_id}",
    response_model=Result[AdminDeleteFileResponse],
    summary="管理员删除文件",
)
def delete_file(
    file_id: int,
    http_request: Request,
    _admin: AdminCurrentUser,
    db: DatabaseSession,
) -> Result[AdminDeleteFileResponse]:
    if file_id <= 0:
        raise AdminFileNotFoundError()
    AdminService(db).delete_file(
        _admin,
        file_id,
        client_ip=client_ip(http_request),
    )
    return Result.success(
        AdminDeleteFileResponse(file_id=file_id, deleted=True),
        "文件已删除",
    )


def client_ip(request: Request) -> str | None:
    """Read the direct client address without trusting forwarding headers."""
    return request.client.host if request.client else None
