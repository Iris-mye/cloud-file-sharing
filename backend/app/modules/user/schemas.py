from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.user.models import SystemRole
from app.schemas.user_extra_attribute_schema import UserExtraAttributeResponse


class UserRegisterRequest(BaseModel):
    """Validated registration payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_]+$",
        examples=["alice"],
    )
    password: str = Field(
        min_length=8,
        max_length=72,
        examples=["ExamplePass123"],
    )
    department: str = Field(min_length=1, max_length=50, examples=["研发部"])
    rank: str = Field(min_length=1, max_length=50, examples=["工程师"])
    role: str = Field(min_length=1, max_length=50, examples=["项目成员"])

    @field_validator("password")
    @classmethod
    def validate_password_byte_length(cls, password: str) -> str:
        if len(password.encode("utf-8")) > 72:
            raise ValueError("密码的 UTF-8 编码长度不能超过 72 字节")
        return password


class UserLoginRequest(BaseModel):
    """Validated login payload."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(min_length=1, max_length=50, examples=["alice"])
    password: str = Field(min_length=1, max_length=72, examples=["ExamplePass123"])


class UserResponse(BaseModel):
    """Safe user data returned to clients; password is excluded."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    department: str
    rank: str
    role: str
    extra_attributes: list[UserExtraAttributeResponse] = []
    system_role: SystemRole
    create_time: datetime


class AuthResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class UserAttributeItem(BaseModel):
    """One read-only CP-ABE attribute and its revocation state."""

    attr_key: str
    attr_label: str
    attr_value: str
    is_revoked: bool = False
    revoked_time: datetime | None = None


class CurrentUserAttributesResponse(BaseModel):
    """Complete base and additional attributes for the signed-in user."""

    base_attributes: list[UserAttributeItem]
    extra_attributes: list[UserAttributeItem]
