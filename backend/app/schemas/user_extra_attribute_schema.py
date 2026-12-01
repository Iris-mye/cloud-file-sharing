from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserExtraAttributeInput(BaseModel):
    """One temporary proj or secret label to assign to a user."""

    attr_key: str = Field(pattern=r"^(proj|secret)$")
    attr_value: str = Field(min_length=1, max_length=50)


class UserExtraAttributeResponse(BaseModel):
    """Safe user extra-attribute response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    attr_key: str
    attr_value: str
    create_time: datetime
    is_revoked: bool = False
