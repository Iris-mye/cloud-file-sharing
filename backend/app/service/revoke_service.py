from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.core.exceptions import AppException, ConflictError
from app.models.user_attribute_revoke import AttributeRevoke
from app.models.user_extra_attribute import UserExtraAttribute
from app.modules.user.models import User
from app.schemas.log_schema import OperationType
from app.schemas.revoke_schema import AttributeRevokeCreateRequest
from app.service.log_service import LogService

ATTRIBUTE_ALIASES = {
    "proj": "proj",
    "secret": "secret",
}


class RevokeUserNotFoundError(AppException):
    """Raised when a revocation targets a missing user."""

    def __init__(self) -> None:
        super().__init__("用户不存在", status_code=404, code=40406)


class RevokeRecordNotFoundError(AppException):
    """Raised when a revocation record does not exist."""

    def __init__(self) -> None:
        super().__init__("撤销记录不存在", status_code=404, code=40407)


class RevokeAttributeValueError(AppException):
    """Raised when the selected attribute value is not assigned to the user."""

    def __init__(self) -> None:
        super().__init__(
            "用户当前不拥有该属性值",
            status_code=422,
            code=42204,
        )


class RevokedAttributeAccessError(AppException):
    """Raised when filtering revoked attributes causes policy denial."""

    def __init__(self) -> None:
        super().__init__(
            "该附加权限属性已被管理员撤销，无法解密",
            status_code=403,
            code=40302,
        )


@dataclass(frozen=True)
class RevokeRecordView:
    """Revocation record joined with actor and target usernames."""

    id: int
    user_id: int
    username: str
    attr_key: str
    attr_value: str
    revoke_time: datetime
    revoke_admin_id: int
    revoke_admin_username: str
    status: int
    is_revoked: bool


class AttributeRevocationService:
    """Manage application-layer attribute revocations."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def revoke(
        self,
        admin: User,
        request: AttributeRevokeCreateRequest,
        client_ip: str | None = None,
    ) -> AttributeRevoke:
        """Create or re-enable one attribute revocation record."""
        user = self._db.get(User, request.user_id)
        if user is None:
            raise RevokeUserNotFoundError()
        attr_key = normalize_attribute_key(request.attr_key)
        attr_value = request.attr_value.strip()
        if attr_value not in self.extra_attribute_values(user.id, attr_key):
            raise RevokeAttributeValueError()

        record = self._db.scalar(
            select(AttributeRevoke).where(
                AttributeRevoke.uid == user.id,
                AttributeRevoke.attr_key == attr_key,
                AttributeRevoke.attr_value == attr_value,
            )
        )
        if record is not None and record.is_revoked:
            raise ConflictError("该属性已处于撤销状态")
        if record is None:
            record = AttributeRevoke(
                uid=user.id,
                attr_key=attr_key,
                attr_value=attr_value,
                revoke_admin_id=admin.id,
                client_ip=client_ip,
                is_revoked=True,
            )
            self._db.add(record)
        else:
            record.is_revoked = True
            record.revoke_time = datetime.now()
            record.revoke_admin_id = admin.id
            record.client_ip = client_ip
        self._db.commit()
        self._db.refresh(record)
        LogService.record(
            actor=admin,
            operation_type=OperationType.ADMIN_REVOKE_ATTR,
            target_id=user.id,
            client_ip=client_ip,
            remark=f"撤销属性：{attr_key}={attr_value}",
        )
        return record

    def restore(
        self,
        admin: User,
        revoke_id: int,
        client_ip: str | None = None,
    ) -> RevokeRecordView:
        """Restore one attribute and remove its application-layer revocation."""
        record = self._db.get(AttributeRevoke, revoke_id)
        if record is None:
            raise RevokeRecordNotFoundError()
        if not record.is_revoked:
            raise ConflictError("该属性已经恢复")
        target_user = self._db.get(User, record.uid)
        view = RevokeRecordView(
            id=record.id,
            user_id=record.uid,
            username=target_user.username if target_user else "已删除用户",
            attr_key=record.attr_key,
            attr_value=record.attr_value,
            revoke_time=datetime.now(),
            revoke_admin_id=admin.id,
            revoke_admin_username=admin.username,
            status=0,
            is_revoked=False,
        )
        self._db.delete(record)
        self._db.commit()
        LogService.record(
            actor=admin,
            operation_type=OperationType.ADMIN_RESTORE_ATTR,
            target_id=view.user_id,
            client_ip=client_ip,
            remark=f"恢复属性并删除撤销记录：{view.attr_key}={view.attr_value}",
        )
        return view

    def list_records(self, user_id: int | None = None) -> list[RevokeRecordView]:
        """Return revocation records, optionally filtered by target user."""
        target_user = aliased(User)
        admin_user = aliased(User)
        statement = (
            select(AttributeRevoke, target_user.username, admin_user.username)
            .join(target_user, target_user.id == AttributeRevoke.uid)
            .outerjoin(admin_user, admin_user.id == AttributeRevoke.revoke_admin_id)
            .order_by(AttributeRevoke.revoke_time.desc())
        )
        if user_id is not None:
            statement = statement.where(AttributeRevoke.uid == user_id)
        return [
            RevokeRecordView(
                id=record.id,
                user_id=record.uid,
                username=username,
                attr_key=record.attr_key,
                attr_value=record.attr_value,
                revoke_time=record.revoke_time,
                revoke_admin_id=record.revoke_admin_id,
                revoke_admin_username=admin_username or "已删除管理员",
                status=1 if record.is_revoked else 0,
                is_revoked=record.is_revoked,
            )
            for record, username, admin_username in self._db.execute(statement).all()
        ]

    def get_record_view(self, revoke_id: int) -> RevokeRecordView:
        """Return one joined revocation record."""
        records = self.list_records()
        for record in records:
            if record.id == revoke_id:
                return record
        raise RevokeRecordNotFoundError()

    def effective_attributes(
        self,
        user: User,
    ) -> tuple[dict[str, str | set[str]], bool]:
        """Filter active revocations out of the user's original attributes."""
        attributes = self.original_attributes(user)
        active_records = list(
            self._db.scalars(
                select(AttributeRevoke).where(
                    AttributeRevoke.uid == user.id,
                    AttributeRevoke.is_revoked.is_(True),
                )
            ).all()
        )
        for record in active_records:
            current_values = attributes.get(record.attr_key)
            if isinstance(current_values, set):
                current_values.discard(record.attr_value)
                if not current_values:
                    attributes.pop(record.attr_key, None)
            elif current_values == record.attr_value:
                attributes.pop(record.attr_key, None)
        return attributes, bool(active_records)

    def original_attributes(self, user: User) -> dict[str, str | set[str]]:
        """Return base identity values and all assigned extra labels."""
        attributes: dict[str, str | set[str]] = {
            "department": user.department,
            "rank": user.rank,
            "role": user.role,
        }
        for attr_key in ("proj", "secret"):
            values = self.extra_attribute_values(user.id, attr_key)
            if values:
                attributes[attr_key] = values
        return attributes

    def extra_attribute_values(self, user_id: int, attr_key: str) -> set[str]:
        """Return all assigned values for one temporary attribute key."""
        return set(
            self._db.scalars(
                select(UserExtraAttribute.attr_value).where(
                    UserExtraAttribute.user_id == user_id,
                    UserExtraAttribute.attr_key == attr_key,
                )
            ).all()
        )


def normalize_attribute_key(attr_key: str) -> str:
    """Map the UI alias dept to the user model's department field."""
    normalized = ATTRIBUTE_ALIASES.get(attr_key.strip().lower())
    if normalized is None:
        raise RevokeAttributeValueError()
    return normalized
