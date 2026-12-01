from pydantic import BaseModel, Field


class PrivateKeyTraceRequest(BaseModel):
    """Administrator request containing a serialized private key."""

    private_key: str = Field(min_length=1, max_length=200_000)


class PrivateKeyTraceResponse(BaseModel):
    """Tracking user resolved from a CP-ABE private key."""

    user_id: int
