from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.file import FileRecord
from app.models.user_attribute_revoke import AttributeRevoke
from app.models.user_extra_attribute import UserExtraAttribute
from app.modules.user.models import User
from app.schemas.admin_schema import (
    AdminUserAttributeUpdateRequest,
    AdminUserResponse,
)
from app.schemas.log_schema import OperationType
from app.schemas.user_extra_attribute_schema import UserExtraAttributeResponse
from app.service.key_service_client import KeyServiceClient
from app.service.log_service import LogService
from app.utils.abe_utils import get_user_effective_attributes
from app.utils.minio_util import MinioConfig, MinioStorage


class AdminUserNotFoundError(AppException):
    """Raised when an administrator targets a missing user."""

    def __init__(self) -> None:
        super().__init__("用户不存在", status_code=404, code=40403)


class AdminFileNotFoundError(AppException):
    """Raised when an administrator targets a missing file."""

    def __init__(self) -> None:
        super().__init__("文件不存在", status_code=404, code=40404)


class AdminStorageMismatchError(AppException):
    """Raised when file metadata points to a different MinIO bucket."""

    def __init__(self) -> None:
        super().__init__(
            "文件存储位置配置不一致，无法安全删除",
            status_code=409,
            code=40901,
        )


class AdminSelfOperationError(AppException):
    """Raised when an administrator attempts to disable or delete self."""

    def __init__(self) -> None:
        super().__init__(
            "不能禁用或删除当前管理员账号",
            status_code=409,
            code=40902,
        )


class AdminService:
    """Administrator use cases for user and file management."""

    def __init__(
        self,
        db: Session,
        key_service_client: KeyServiceClient | None = None,
        storage: MinioStorage | None = None,
    ) -> None:
        self._db = db
        self._key_service = key_service_client
        self._storage = storage

    def list_users(self) -> list[User]:
        """Return every user without exposing the ABE private key."""
        statement = select(User).order_by(User.id.asc())
        return list(self._db.scalars(statement).all())

    def to_admin_user_response(
        self,
        user: User,
        include_revoked: bool = True,
    ) -> AdminUserResponse:
        """Build admin user data for audit or effective-detail views."""
        effective = get_user_effective_attributes(self._db, user.id)
        extra_attributes: list[UserExtraAttributeResponse] = []

        for item in user.extra_attributes:
            source_values = (
                effective.original_values
                if include_revoked
                else effective.values
            )
            source_items = source_values.get(item.attr_key)
            if (
                not isinstance(source_items, set)
                or item.attr_value not in source_items
            ):
                continue
            is_revoked = (
                include_revoked
                and (item.attr_key, item.attr_value) in effective.revoked_pairs
            )
            extra_attributes.append(
                UserExtraAttributeResponse(
                    id=item.id,
                    attr_key=item.attr_key,
                    attr_value=item.attr_value,
                    create_time=item.create_time,
                    is_revoked=is_revoked,
                )
            )

        return AdminUserResponse(
            id=user.id,
            username=user.username,
            department=user.department,
            rank=user.rank,
            role=user.role,
            extra_attributes=extra_attributes,
            is_enabled=user.is_enabled,
            status=user.status,
            create_time=user.create_time,
        )

    def get_user_detail(self, user_id: int) -> AdminUserResponse:
        """Return one user's effective attributes for the detail dialog."""
        user = self._db.get(User, user_id)
        if user is None:
            raise AdminUserNotFoundError()
        return self.to_admin_user_response(user, include_revoked=False)

    def list_files(self) -> list[FileRecord]:
        """Return all file records for administrator traceability audits."""
        statement = select(FileRecord).order_by(
            FileRecord.upload_time.desc(),
            FileRecord.id.desc(),
        )
        return list(self._db.scalars(statement).all())

    def set_user_enabled(
        self,
        admin: User,
        user_id: int,
        is_enabled: bool,
        client_ip: str | None = None,
    ) -> User:
        """Enable or disable a user account without deleting audit history."""
        if admin.id == user_id and not is_enabled:
            raise AdminSelfOperationError()
        user = self._db.get(User, user_id)
        if user is None:
            raise AdminUserNotFoundError()
        user.is_enabled = is_enabled
        self._commit_user_changes(user)
        LogService.record(
            actor=admin,
            operation_type=(
                OperationType.ADMIN_ENABLE_USER
                if is_enabled
                else OperationType.ADMIN_DISABLE_USER
            ),
            target_id=user.id,
            client_ip=client_ip,
            remark=f"管理员{'启用' if is_enabled else '禁用'}用户：{user.username}",
        )
        return user

    def delete_user(self, admin: User, user_id: int) -> None:
        """Delete a user, owned objects, and file records while retaining logs."""
        if admin.id == user_id:
            raise AdminSelfOperationError()
        user = self._db.get(User, user_id)
        if user is None:
            raise AdminUserNotFoundError()

        records = list(
            self._db.scalars(
                select(FileRecord).where(FileRecord.upload_uid == user_id)
            ).all()
        )
        if any(record.minio_bucket != self.storage.bucket for record in records):
            raise AdminStorageMismatchError()
        for record in records:
            self.storage.delete(record.minio_object_name)
            self._db.delete(record)
        revocations = list(
            self._db.scalars(
                select(AttributeRevoke).where(
                    AttributeRevoke.uid == user_id
                )
            ).all()
        )
        for revocation in revocations:
            self._db.delete(revocation)
        self._db.delete(user)
        try:
            self._db.commit()
        except SQLAlchemyError:
            self._db.rollback()
            raise

    def update_user_attributes(
        self,
        admin: User,
        request: AdminUserAttributeUpdateRequest,
        client_ip: str | None = None,
    ) -> User:
        """Update attributes and replace sk for application-layer revocation."""
        user = self._db.get(User, request.user_id)
        if user is None:
            raise AdminUserNotFoundError()

        effective_before = get_user_effective_attributes(self._db, user.id)
        old_extra_attributes = extra_attribute_pairs(user.extra_attributes)
        desired_extra_attributes = (
            old_extra_attributes
            if request.extra_attributes is None
            else normalize_extra_attributes(request.extra_attributes)
        )
        user.department = request.department
        user.rank = request.rank
        removed_revocation_pairs: list[tuple[str, str]] = []
        if request.extra_attributes is not None:
            desired_pairs = set(desired_extra_attributes)
            active_revocations = list(
                self._db.scalars(
                    select(AttributeRevoke).where(
                        AttributeRevoke.uid == user.id,
                        AttributeRevoke.is_revoked.is_(True),
                    )
                ).all()
            )
            for revocation in active_revocations:
                pair = (revocation.attr_key, revocation.attr_value)
                if pair not in desired_pairs:
                    continue
                self._db.delete(revocation)
                removed_revocation_pairs.append(pair)

            existing_pairs = {
                (item.attr_key, item.attr_value) for item in user.extra_attributes
            }
            for key, value in desired_extra_attributes:
                if (key, value) not in existing_pairs:
                    user.extra_attributes.append(
                        UserExtraAttribute(attr_key=key, attr_value=value)
                    )
        self._db.flush()
        effective_after = get_user_effective_attributes(self._db, user.id)
        user.abe_private_key = self.key_service.keygen(
            user.id,
            effective_after.values,
        )
        self._commit_user_changes(user)
        LogService.record(
            actor=admin,
            operation_type=OperationType.KEY_GENERATE,
            target_id=user.id,
            client_ip=client_ip,
            remark="CP-ABE私钥签发",
        )
        LogService.record(
            actor=admin,
            operation_type=OperationType.ADMIN_EDIT_ATTR,
            target_id=user.id,
            client_ip=client_ip,
            remark=f"部门：{user.department}；职级：{user.rank}",
        )
        for attr_key, attr_value in removed_revocation_pairs:
            LogService.record(
                actor=admin,
                operation_type=OperationType.ADMIN_RESTORE_ATTR,
                target_id=user.id,
                client_ip=client_ip,
                remark=f"重新分配附加属性并移除撤销记录：{attr_key}={attr_value}",
            )
        if _effective_extra_pairs(effective_before.values) != _effective_extra_pairs(
            effective_after.values
        ):
            LogService.record(
                actor=admin,
                operation_type=OperationType.ADMIN_EDIT_EXTRA_ATTR,
                target_id=user.id,
                client_ip=client_ip,
                remark=format_extra_attribute_remark(desired_extra_attributes),
            )
        return user

    def delete_file(
        self,
        admin: User,
        file_id: int,
        client_ip: str | None = None,
    ) -> None:
        """Delete one MinIO object and its database metadata record."""
        record = self._db.get(FileRecord, file_id)
        if record is None:
            raise AdminFileNotFoundError()
        if record.minio_bucket != self.storage.bucket:
            raise AdminStorageMismatchError()

        deleted_file_name = record.file_name
        self.storage.delete(record.minio_object_name)
        self._db.delete(record)
        try:
            self._db.commit()
        except SQLAlchemyError:
            self._db.rollback()
            raise
        LogService.record(
            actor=admin,
            operation_type=OperationType.ADMIN_DELETE_FILE,
            target_id=file_id,
            client_ip=client_ip,
            remark=f"管理员删除文件：{deleted_file_name}",
        )

    @property
    def key_service(self) -> KeyServiceClient:
        """Create the configured key-service client on first use."""
        if self._key_service is None:
            self._key_service = KeyServiceClient()
        return self._key_service

    @property
    def storage(self) -> MinioStorage:
        """Create the configured MinIO client on first use."""
        if self._storage is None:
            self._storage = MinioStorage(MinioConfig.from_environment())
        return self._storage

    def _commit_user_changes(self, user: User) -> None:
        try:
            self._db.commit()
            self._db.refresh(user)
        except SQLAlchemyError:
            self._db.rollback()
            raise


def normalize_extra_attributes(attributes) -> list[tuple[str, str]]:
    """Validate and deduplicate administrator-assigned temporary tags."""
    normalized: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in attributes:
        key = item.attr_key.strip().lower()
        value = item.attr_value.strip()
        pair = (key, value)
        if key not in {"proj", "secret"} or not value or pair in seen:
            continue
        seen.add(pair)
        normalized.append(pair)
    return normalized


def extra_attribute_pairs(
    attributes: list[UserExtraAttribute],
) -> list[tuple[str, str]]:
    """Convert ORM extra attributes into normalized key/value pairs."""
    return sorted((item.attr_key, item.attr_value) for item in attributes)


def _effective_extra_pairs(
    attributes: dict[str, str | set[str]],
) -> set[tuple[str, str]]:
    """Return effective project and secrecy values as key/value pairs."""
    pairs: set[tuple[str, str]] = set()
    for attr_key in ("proj", "secret"):
        values = attributes.get(attr_key)
        if isinstance(values, set):
            pairs.update((attr_key, attr_value) for attr_value in values)
    return pairs


def format_extra_attribute_remark(attributes: list[tuple[str, str]]) -> str:
    """Create a concise, non-sensitive extra-attribute audit description."""
    if not attributes:
        return "附加标签已清空并重新生成用户SK"
    values = "；".join(f"{key}={value}" for key, value in attributes)
    return f"附加标签更新为 {values}，已重新生成用户SK"
