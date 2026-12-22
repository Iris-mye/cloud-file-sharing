import logging

from fastapi import FastAPI, HTTPException

from app.key_service import (
    KeyServiceAccessDeniedError,
    KeyServiceOperationError,
    admin_decrypt_aes_key,
    decrypt_aes_key,
    encrypt_aes_key,
    initialize_authority,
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

logger = logging.getLogger(__name__)

app = FastAPI(
    title="CP-ABE Key Service",
    version="2.0.0",
    description="Charm-Crypto BSW07 CP-ABE authority service",
)


@app.on_event("startup")
def startup() -> None:
    """Initialize global pk/mk once when the service boots."""
    try:
        initialize_authority()
    except Exception:
        logger.exception("CP-ABE authority initialization failed")


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    """Return service health and implementation mode."""
    return HealthResponse(status="ok", mode="charm-bsw07")


@app.post("/api/v1/keys/user", response_model=PrivateKeyResponse, tags=["Keys"])
def create_user_key(request: UserKeyRequest) -> PrivateKeyResponse:
    """Issue one CP-ABE user private key."""
    try:
        return issue_user_private_key(request)
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/keys/aes/encrypt", response_model=CiphertextResponse, tags=["Keys"])
def encrypt_key(request: AesEncryptRequest) -> CiphertextResponse:
    """Encrypt one AES key under an access policy."""
    try:
        return encrypt_aes_key(request)
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/keys/aes/decrypt", response_model=AesKeyResponse, tags=["Keys"])
def decrypt_key(request: AesDecryptRequest) -> AesKeyResponse:
    """Decrypt one AES key with a user private key."""
    try:
        return decrypt_aes_key(request)
    except KeyServiceAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/keys/aes/admin-decrypt", response_model=AesKeyResponse, tags=["Keys"])
def admin_decrypt_key(request: AdminDecryptRequest) -> AesKeyResponse:
    """Decrypt one AES key for administrator recovery."""
    try:
        return admin_decrypt_aes_key(request)
    except KeyServiceAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/keys/trace", response_model=KeyTraceResponse, tags=["Keys"])
def trace_key(request: KeyTraceRequest) -> KeyTraceResponse:
    """Trace the uid embedded in a private key."""
    try:
        return trace_private_key(request.private_key)
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/system/info", response_model=SystemInfoResponse, tags=["System"])
def get_system_info() -> SystemInfoResponse:
    """Return public authority metadata."""
    try:
        return system_info()
    except KeyServiceOperationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/v1/system/master-key", response_model=MasterKeyResponse, tags=["System"])
def get_master_key() -> MasterKeyResponse:
    """Return a non-sensitive master-key placeholder."""
    return reveal_master_key()
