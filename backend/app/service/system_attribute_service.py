from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ConflictError
from app.models.system_attribute import SystemAttribute
from app.schemas.system_schema import SystemAttributeCreateRequest

ALLOWED_ATTRIBUTE_TYPES = {"department", "rank", "role", "proj", "secret"}


class SystemAttributeNotFoundError(AppException):
    """Raised when an attribute dictionary entry does not exist."""

    def __init__(self) -> None:
        super().__init__("属性选项不存在", status_code=404, code=40405)


class SystemAttributeValidationError(AppException):
    """Raised when an unsupported attribute type is submitted."""

    def __init__(self) -> None:
        super().__init__("属性类型不合法", status_code=422, code=42203)


class SystemAttributeService:
    """Manage the administrator-maintained CP-ABE attribute dictionary."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_all(self) -> list[SystemAttribute]:
        """Return every configured dictionary value."""
        statement = select(SystemAttribute).order_by(
            SystemAttribute.attribute_type.asc(),
            SystemAttribute.id.asc(),
        )
        return list(self._db.scalars(statement).all())

    def list_enabled(self) -> list[SystemAttribute]:
        """Return selectable values for registration and policy builders."""
        statement = (
            select(SystemAttribute)
            .where(SystemAttribute.is_enabled.is_(True))
            .order_by(SystemAttribute.attribute_type.asc(), SystemAttribute.id.asc())
        )
        return list(self._db.scalars(statement).all())

    def create(self, request: SystemAttributeCreateRequest) -> SystemAttribute:
        """Add a new supported attribute value."""
        attribute_value = request.attribute_value.strip()
        if not attribute_value or request.attribute_type not in ALLOWED_ATTRIBUTE_TYPES:
            raise SystemAttributeValidationError()
        record = SystemAttribute(
            attribute_type=request.attribute_type,
            attribute_value=attribute_value,
            is_enabled=True,
        )
        self._db.add(record)
        try:
            self._db.commit()
            self._db.refresh(record)
            return record
        except IntegrityError as exception:
            self._db.rollback()
            raise ConflictError("该属性选项已存在") from exception

    def set_enabled(self, attribute_id: int, is_enabled: bool) -> SystemAttribute:
        """Enable or disable one attribute value."""
        record = self._db.get(SystemAttribute, attribute_id)
        if record is None:
            raise SystemAttributeNotFoundError()
        record.is_enabled = is_enabled
        self._db.commit()
        self._db.refresh(record)
        return record

    def delete(self, attribute_id: int) -> None:
        """Delete one attribute dictionary value."""
        record = self._db.get(SystemAttribute, attribute_id)
        if record is None:
            raise SystemAttributeNotFoundError()
        self._db.delete(record)
        self._db.commit()
