from sqlalchemy.orm import Session

from app.modules.user.models import User
from app.modules.user.schemas import (
    CurrentUserAttributesResponse,
    UserAttributeItem,
)
from app.utils.abe_utils import get_user_effective_attributes

ATTRIBUTE_LABELS = {
    "department": "部门",
    "rank": "职级",
    "role": "角色",
    "proj": "项目标签",
    "secret": "保密等级",
}


class UserAttributeService:
    """Build the signed-in user's complete read-only attribute view."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_current_user_attributes(
        self,
        user: User,
    ) -> CurrentUserAttributesResponse:
        """Return base attributes and effective additional attributes."""
        effective = get_user_effective_attributes(self._db, user.id)
        return CurrentUserAttributesResponse(
            base_attributes=self._base_attributes(effective.values),
            extra_attributes=self._extra_attributes(effective.values),
        )

    def _base_attributes(
        self,
        attributes: dict[str, str | set[str]],
    ) -> list[UserAttributeItem]:
        """Build immutable base attributes from effective values."""
        return [
            self._attribute_item("department", attributes["department"]),
            self._attribute_item("rank", attributes["rank"]),
            self._attribute_item("role", attributes["role"]),
        ]

    def _extra_attributes(
        self,
        attributes: dict[str, str | set[str]],
    ) -> list[UserAttributeItem]:
        """Build only the additional attributes still effective."""
        items: list[UserAttributeItem] = []
        for attr_key in ("proj", "secret"):
            values = attributes.get(attr_key)
            if not isinstance(values, set):
                continue
            items.extend(
                self._attribute_item(attr_key, attr_value)
                for attr_value in sorted(values)
            )
        return items

    def _attribute_item(
        self,
        attr_key: str,
        attr_value: str,
    ) -> UserAttributeItem:
        """Create one safe attribute response item."""
        return UserAttributeItem(
            attr_key=attr_key,
            attr_label=ATTRIBUTE_LABELS[attr_key],
            attr_value=attr_value,
            is_revoked=False,
            revoked_time=None,
        )
