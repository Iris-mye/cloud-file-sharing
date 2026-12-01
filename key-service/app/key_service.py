import base64
import json
from datetime import datetime, timezone
from typing import Any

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
    """Raised when a mock key operation receives invalid data."""


def issue_user_private_key(request: UserKeyRequest) -> PrivateKeyResponse:
    """Issue a deterministic mock private key with a uid watermark."""
    payload = {
        "mode": "mock",
        "uid": request.user_id,
        "attributes": request.attributes,
    }
    return PrivateKeyResponse(private_key=_encode_json(payload))


def encrypt_aes_key(request: AesEncryptRequest) -> CiphertextResponse:
    """Encode and wrap an AES-256 key with the requested policy."""
    aes_key = _decode_base64(request.aes_key)
    _validate_aes_key(aes_key)
    payload = {
        "mode": "mock",
        "access_policy": request.access_policy,
        "aes_key": request.aes_key,
    }
    return CiphertextResponse(ciphertext=_encode_json(payload))


def decrypt_aes_key(request: AesDecryptRequest) -> AesKeyResponse:
    """Recover an AES key from mock ciphertext and a tracked private key."""
    _read_private_key_payload(request.private_key)
    return _extract_mock_aes_key(request.ciphertext)


def admin_decrypt_aes_key(request: AdminDecryptRequest) -> AesKeyResponse:
    """Recover an AES key without a user private key for admin recovery."""
    return _extract_mock_aes_key(request.ciphertext)


def trace_private_key(private_key: str) -> KeyTraceResponse:
    """Extract the uid watermark from a serialized private key."""
    payload = _read_private_key_payload(private_key)
    user_id = payload.get("uid")
    if not isinstance(user_id, int) or user_id <= 0:
        raise KeyServiceOperationError("私钥中未找到有效追踪UID")
    return KeyTraceResponse(user_id=user_id)


def system_info() -> SystemInfoResponse:
    """Return stable mock authority metadata."""
    return SystemInfoResponse(
        public_key="MOCK_CPABE_PUBLIC_KEY",
        master_key_masked="仅保存在密钥服务端",
        initialized_at=datetime.now(timezone.utc),
        pairing_group="MOCK_BN254",
    )


def reveal_master_key() -> MasterKeyResponse:
    """Do not expose mock master-key material."""
    return MasterKeyResponse(master_key="MSK仅保存在密钥服务端")


def _read_private_key_payload(private_key: str) -> dict[str, Any]:
    payload = _decode_json(private_key)
    if payload.get("mode") != "mock":
        raise KeyServiceOperationError("不支持的私钥格式")
    return payload


def _extract_mock_aes_key(ciphertext: str) -> AesKeyResponse:
    payload = _decode_json(ciphertext)
    if payload.get("mode") != "mock":
        raise KeyServiceOperationError("不支持的AES密钥密文格式")
    aes_key_text = payload.get("aes_key")
    if not isinstance(aes_key_text, str):
        raise KeyServiceOperationError("AES密钥密文格式不合法")
    _validate_aes_key(_decode_base64(aes_key_text))
    return AesKeyResponse(aes_key=aes_key_text)


def _validate_aes_key(aes_key: bytes) -> None:
    if len(aes_key) != 32:
        raise KeyServiceOperationError("AES密钥必须为256位")


def _encode_json(payload: dict[str, Any]) -> str:
    raw = json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return base64.b64encode(raw).decode("ascii")


def _decode_json(value: str) -> dict[str, Any]:
    try:
        raw = base64.b64decode(value, validate=True)
    except ValueError:
        raw = value.encode("utf-8")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exception:
        raise KeyServiceOperationError("密文或私钥文本格式不合法") from exception
    if not isinstance(payload, dict):
        raise KeyServiceOperationError("密文或私钥结构不合法")
    return payload


def _decode_base64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as exception:
        raise KeyServiceOperationError("Base64数据格式不合法") from exception
