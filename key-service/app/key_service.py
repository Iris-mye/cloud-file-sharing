import base64

from app.cpabe import (
    AES_KEY_SIZE,
    CpabeAttributeMismatchError,
    CpabeError,
    CpabeNotReadyError,
    authority,
)
from app.schemas import (
    AesDecryptRequest,
    AesEncryptRequest,
    AdminDecryptRequest,
    AesKeyResponse,
    CiphertextResponse,
    KeyTraceResponse,
    MasterKeyResponse,
    PrivateKeyResponse,
    SystemInfoResponse,
    UserKeyRequest,
)


class KeyServiceOperationError(Exception):
    """Raised when a CP-ABE key operation cannot be completed."""


class KeyServiceAccessDeniedError(KeyServiceOperationError):
    """Raised when attributes cannot satisfy the ciphertext policy."""


def issue_user_private_key(request: UserKeyRequest) -> PrivateKeyResponse:
    """Issue one real BSW07 private key with an embedded uid attribute."""
    private_key = _call(lambda: authority().keygen(request.user_id, request.attributes))
    return PrivateKeyResponse(private_key=private_key)


def encrypt_aes_key(request: AesEncryptRequest) -> CiphertextResponse:
    """Encrypt an AES-256 key under a CP-ABE access policy."""
    aes_key = _decode_base64(request.aes_key)
    if len(aes_key) != AES_KEY_SIZE:
        raise KeyServiceOperationError("AES密钥必须为256位")
    ciphertext = _call(lambda: authority().encrypt_key(aes_key, request.access_policy))
    return CiphertextResponse(ciphertext=_encode_base64(ciphertext))


def decrypt_aes_key(request: AesDecryptRequest) -> AesKeyResponse:
    """Decrypt an AES key with a user private key."""
    payload = _decode_base64(request.ciphertext)
    aes_key = _call(lambda: authority().decrypt_key(payload, request.private_key))
    return AesKeyResponse(aes_key=_encode_base64(aes_key))


def admin_decrypt_aes_key(request: AdminDecryptRequest) -> AesKeyResponse:
    """Recover an AES key through the administrator branch."""
    payload = _decode_base64(request.ciphertext)
    aes_key = _call(lambda: authority().admin_decrypt_key(payload))
    return AesKeyResponse(aes_key=_encode_base64(aes_key))


def trace_private_key(private_key: str) -> KeyTraceResponse:
    """Resolve the uid watermark embedded in a private key."""
    user_id = _call(lambda: authority().trace(private_key))
    if not isinstance(user_id, int) or user_id <= 0:
        raise KeyServiceOperationError("私钥中未找到有效追踪UID")
    return KeyTraceResponse(user_id=user_id)


def system_info() -> SystemInfoResponse:
    """Return public authority metadata."""
    public_key = authority().public_key_text()
    return SystemInfoResponse(
        public_key=f"{public_key[:48]}...",
        master_key_masked="仅保存在密钥服务端",
        initialized_at=authority().initialized_at(),
        pairing_group=authority()._group_name,
    )


def reveal_master_key() -> MasterKeyResponse:
    """Do not expose master-key material over the API."""
    return MasterKeyResponse(master_key="MSK仅保存在密钥服务端")


def initialize_authority() -> None:
    """Create the global CP-ABE keys on service startup."""
    authority().setup()


def _call(operation):
    try:
        return operation()
    except CpabeAttributeMismatchError as exc:
        raise KeyServiceAccessDeniedError(str(exc)) from exc
    except CpabeNotReadyError as exc:
        raise KeyServiceOperationError(str(exc)) from exc
    except CpabeError as exc:
        raise KeyServiceOperationError(str(exc)) from exc


def _decode_base64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as exc:
        raise KeyServiceOperationError("Base64数据格式不合法") from exc


def _encode_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")
