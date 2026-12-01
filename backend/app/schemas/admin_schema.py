from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user_extra_attribute_schema import (
    UserExtraAttributeInput,
    UserExtraAttributeResponse,
)


class AdminUserResponse(BaseModel):
    """Administrator-visible user fields without sensitive ABE keys."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    department: str
    rank: str
    role: str
    extra_attributes: list[UserExtraAttributeResponse] = []
    is_enabled: bool
    status: str
    create_time: datetime


class AdminUserAttributeUpdateRequest(BaseModel):
    """Attributes updated by an administrator."""

    user_id: int = Field(gt=0, examples=[2])
    department: str = Field(min_length=1, max_length=50, examples=["财务部"])
    rank: str = Field(min_length=1, max_length=50, examples=["主管"])
    extra_attributes: list[UserExtraAttributeInput] | None = None


class AdminFileResponse(BaseModel):
    """File metadata exposed for administrator traceability audits."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    minio_object_name: str
    minio_bucket: str
    access_policy: str
    file_size: int
    is_public: bool
    upload_uid: int
    upload_time: datetime


class AdminDeleteFileResponse(BaseModel):
    """Result returned after administrator file deletion."""

    file_id: int
    deleted: bool


class AdminUserStatusRequest(BaseModel):
    """Enable or disable one user account."""

    is_enabled: bool
