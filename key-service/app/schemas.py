from datetime import datetime

from pydantic import BaseModel, Field

AttributeValue = str | list[str]


class UserKeyRequest(BaseModel):
    """Business attributes used to issue one user private key."""

    user_id: int = Field(gt=0)
    attributes: dict[str, AttributeValue]


class PrivateKeyResponse(BaseModel):
    """Base64-encoded serialized private key."""

    private_key: str


class AesEncryptRequest(BaseModel):
    """AES key and access policy to encrypt."""

    aes_key: str
    access_policy: str = Field(min_length=1, max_length=2000)


class CiphertextResponse(BaseModel):
    """Base64-encoded wrapped AES key."""

    ciphertext: str


class AesDecryptRequest(BaseModel):
    """Wrapped AES key and serialized user private key."""

    ciphertext: str
    private_key: str


class AdminDecryptRequest(BaseModel):
    """Wrapped AES key for administrator recovery."""

    ciphertext: str


class AesKeyResponse(BaseModel):
    """Base64-encoded AES-256 key."""

    aes_key: str


class KeyTraceRequest(BaseModel):
    """Private key submitted for tracking inspection."""

    private_key: str = Field(min_length=1, max_length=200_000)


class KeyTraceResponse(BaseModel):
    """User resolved from the private-key tracking watermark."""

    user_id: int


class HealthResponse(BaseModel):
    """Key-service health and implementation mode."""

    status: str
    mode: str


class SystemInfoResponse(BaseModel):
    """Mock system key metadata."""

    public_key: str
    master_key_masked: str
    initialized_at: datetime
    pairing_group: str


class MasterKeyResponse(BaseModel):
    """Mock master-key response retained for API compatibility."""

    master_key: str
