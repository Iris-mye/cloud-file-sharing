from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SystemInfoResponse(BaseModel):
    """Safe administrator-facing CP-ABE initialization information."""

    public_key: str
    master_key_masked: str
    initialized_at: datetime
    pairing_group: str


class MasterKeyResponse(BaseModel):
    """Full master key returned only by an explicit administrator request."""

    master_key: str


class SystemAttributeResponse(BaseModel):
    """One configurable department, rank, or role value."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    attribute_type: str
    attribute_value: str
    is_enabled: bool
    create_time: datetime


class SystemAttributeCreateRequest(BaseModel):
    """Create one supported attribute dictionary value."""

    attribute_type: str = Field(pattern=r"^(department|rank|role|proj|secret)$")
    attribute_value: str = Field(min_length=1, max_length=50)


class SystemAttributeStatusRequest(BaseModel):
    """Enable or disable one attribute dictionary value."""

    is_enabled: bool
