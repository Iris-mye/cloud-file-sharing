from fastapi import FastAPI, HTTPException

from app.key_service import (
    KeyServiceOperationError,
    admin_decrypt_aes_key,
    decrypt_aes_key,
    encrypt_aes_key,
    issue_user_private_key,
    reveal_master_key,
    system_info,
    trace_private_key,
)
from app.schemas import (
    AesDecryptRequest,
    AesEncryptRequest,
    AdminDecryptRequest,
    AesKeyResponse,
    CiphertextResponse,
    HealthResponse,
    KeyTraceRequest,
    KeyTraceResponse,
    MasterKeyResponse,
    PrivateKeyResponse,
    SystemInfoResponse,
    UserKeyRequest,
)

app = FastAPI(
    title="CP-ABE Key Service",
    version="1.0.0",
    description="Mock CP-ABE key service for container integration testing",
)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    """Return service health and implementation mode."""
    return HealthResponse(status="ok", mode="mock")


@app.post(
    "/api/v1/keys/user",
    response_model=PrivateKeyResponse,
    tags=["Keys"],
)
def create_user_key(request: UserKeyRequest) -> PrivateKeyResponse:
    """Issue one mock user private key with uid tracking."""
    return issue_user_private_key(request)


@app.post(
    "/api/v1/keys/aes/encrypt",
    response_model=CiphertextResponse,
    tags=["Keys"],
)
def encrypt_key(request: AesEncryptRequest) -> CiphertextResponse:
    """Encrypt one AES key under an access policy."""
    try:
        return encrypt_aes_key(request)
    except KeyServiceOperationError as exception:
        raise HTTPException(status_code=422, detail=str(exception)) from exception


@app.post(
    "/api/v1/keys/aes/decrypt",
    response_model=AesKeyResponse,
    tags=["Keys"],
)
def decrypt_key(request: AesDecryptRequest) -> AesKeyResponse:
    """Decrypt one AES key with a user private key."""
    try:
        return decrypt_aes_key(request)
    except KeyServiceOperationError as exception:
        raise HTTPException(status_code=400, detail=str(exception)) from exception


@app.post(
    "/api/v1/keys/aes/admin-decrypt",
    response_model=AesKeyResponse,
    tags=["Keys"],
)
def admin_decrypt_key(request: AdminDecryptRequest) -> AesKeyResponse:
    """Decrypt one AES key for administrator recovery."""
    try:
        return admin_decrypt_aes_key(request)
    except KeyServiceOperationError as exception:
        raise HTTPException(status_code=400, detail=str(exception)) from exception


@app.post(
    "/api/v1/keys/trace",
    response_model=KeyTraceResponse,
    tags=["Keys"],
)
def trace_key(request: KeyTraceRequest) -> KeyTraceResponse:
    """Trace the user uid embedded in a private key."""
    try:
        return trace_private_key(request.private_key)
    except KeyServiceOperationError as exception:
        raise HTTPException(status_code=422, detail=str(exception)) from exception


@app.get(
    "/api/v1/system/info",
    response_model=SystemInfoResponse,
    tags=["System"],
)
def get_system_info() -> SystemInfoResponse:
    """Return mock authority metadata."""
    return system_info()


@app.get(
    "/api/v1/system/master-key",
    response_model=MasterKeyResponse,
    tags=["System"],
)
def get_master_key() -> MasterKeyResponse:
    """Return the non-sensitive mock key placeholder."""
    return reveal_master_key()
