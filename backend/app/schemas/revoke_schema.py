from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AttributeRevokeCreateRequest(BaseModel):
    """Request to revoke one attribute value from a user."""

    user_id: int = Field(gt=0)
    attr_key: str = Field(pattern=r"^(proj|secret)$")
    attr_value: str = Field(min_length=1, max_length=50)


class AttributeRevokeResponse(BaseModel):
    """Safe revocation record response."""

    model_config = ConfigDict(from_attributes=True)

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
