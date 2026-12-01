from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import CpabePolicyError
from app.models.user_attribute_revoke import AttributeRevoke
from app.models.user_extra_attribute import UserExtraAttribute
from app.modules.user.models import User

ALLOW_REVOKE_KEYS = frozenset({"proj", "secret"})


def parse_policy_token(raw_token: str) -> str:
    """Reject the private-key tracking uid from access policies."""
    key, separator, _value = raw_token.partition(":")
    if separator == ":" and key.strip().lower() == "uid":
        error = CpabePolicyError()
        error.message = "uid为系统追踪属性，不允许用于访问策略"
        raise error
    return raw_token


@dataclass(frozen=True)
class EffectiveAttributes:
    """Original user attributes and values remaining after revocations."""

    original_values: dict[str, str | set[str]]
    values: dict[str, str | set[str]]
    revoked_pairs: frozenset[tuple[str, str]]

    @property
    def has_revocations(self) -> bool:
        """Return whether an active extra-attribute revocation exists."""
        return bool(self.revoked_pairs)


def get_user_effective_attributes(
    db: Session,
    user_id: int,
) -> EffectiveAttributes:
    """Return original and effective attributes for one user."""
    user = db.get(User, user_id)
    if user is None:
        raise LookupError("用户不存在")

    original_values = _load_original_attributes(db, user)
    revoked_pairs = frozenset(
        (record.attr_key, record.attr_value)
        for record in db.scalars(
            select(AttributeRevoke).where(
                AttributeRevoke.uid == user_id,
                AttributeRevoke.attr_key.in_(ALLOW_REVOKE_KEYS),
            )
        ).all()
    )
    effective_values = _copy_attribute_values(original_values)

    for attr_key, attr_value in revoked_pairs:
        _remove_revoked_value(effective_values, attr_key, attr_value)

    return EffectiveAttributes(
        original_values=original_values,
        values=effective_values,
        revoked_pairs=revoked_pairs,
    )


def _load_original_attributes(
    db: Session,
    user: User,
) -> dict[str, str | set[str]]:
    """Load base attributes and assigned project/secrecy labels."""
    attributes: dict[str, str | set[str]] = {
        "department": user.department,
        "rank": user.rank,
        "role": user.role,
    }
    rows = db.execute(
        select(
            UserExtraAttribute.attr_key,
            UserExtraAttribute.attr_value,
        ).where(UserExtraAttribute.user_id == user.id)
    ).all()

    for attr_key, attr_value in rows:
        if attr_key not in ALLOW_REVOKE_KEYS:
            continue
        current_values = attributes.setdefault(attr_key, set())
        if isinstance(current_values, set):
            current_values.add(attr_value)

    return attributes


def _copy_attribute_values(
    attributes: dict[str, str | set[str]],
) -> dict[str, str | set[str]]:
    """Copy mutable attribute sets before applying revocations."""
    return {
        key: set(value) if isinstance(value, set) else value
        for key, value in attributes.items()
    }


def _remove_revoked_value(
    attributes: dict[str, str | set[str]],
    attr_key: str,
    attr_value: str,
) -> None:
    """Remove one active revocation from the copied attribute values."""
    current_values = attributes.get(attr_key)
    if isinstance(current_values, set):
        current_values.discard(attr_value)
        if not current_values:
            attributes.pop(attr_key, None)
    elif current_values == attr_value:
        attributes.pop(attr_key, None)
