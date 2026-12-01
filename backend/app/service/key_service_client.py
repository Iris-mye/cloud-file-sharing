import base64
import json
import os
from collections.abc import Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.exceptions import AppException


class KeyServiceError(AppException):
    """Raised when the key-service rejects or cannot process a request."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message, status_code=status_code, code=50202)


class KeyServiceClient:
    """HTTP client for all CP-ABE cryptographic operations."""

    def __init__(self, base_url: str | None = None, timeout: int = 10) -> None:
        configured_url = base_url or os.getenv("KEY_SERVICE_URL", "")
        self._base_url = configured_url.rstrip("/")
        if not self._base_url:
            raise KeyServiceError("KEY_SERVICE_URL未配置", status_code=503)
        self._timeout = timeout

    def keygen(
        self,
        user_id: int,
        attributes: Mapping[str, str | list[str]],
    ) -> bytes:
        """Issue one serialized user private key."""
        payload = self._post(
            "/api/v1/keys/user",
            {
                "user_id": user_id,
                "attributes": _json_attributes(attributes),
            },
        )
        return _decode_base64_field(payload, "private_key")

    def encrypt_aes_key(self, aes_key: bytes, access_policy: str) -> bytes:
        """Encrypt an AES key under a CP-ABE access policy."""
        payload = self._post(
            "/api/v1/keys/aes/encrypt",
            {
                "aes_key": base64.b64encode(aes_key).decode("ascii"),
                "access_policy": access_policy,
            },
        )
        return _decode_base64_field(payload, "ciphertext")

    def decrypt_aes_key(self, ciphertext: bytes, private_key: bytes) -> bytes:
        """Decrypt an AES key with the user's private key."""
        payload = self._post(
            "/api/v1/keys/aes/decrypt",
            {
                "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
                "private_key": private_key.decode("utf-8"),
            },
        )
        return _decode_base64_field(payload, "aes_key")

    def admin_decrypt_key(self, ciphertext: bytes) -> bytes:
        """Decrypt an AES key through the administrator recovery branch."""
        payload = self._post(
            "/api/v1/keys/aes/admin-decrypt",
            {"ciphertext": base64.b64encode(ciphertext).decode("ascii")},
        )
        return _decode_base64_field(payload, "aes_key")

    def trace_private_key(self, private_key: str) -> int:
        """Resolve the user id embedded in a leaked private key."""
        payload = self._post(
            "/api/v1/keys/trace",
            {"private_key": private_key},
        )
        user_id = payload.get("user_id")
        if not isinstance(user_id, int) or user_id <= 0:
            raise KeyServiceError("密钥服务返回了无效的追踪用户ID")
        return user_id

    def system_info(self) -> dict:
        """Return non-secret authority metadata from key-service."""
        return self._get("/api/v1/system/info")

    def reveal_master_key(self) -> dict:
        """Return key-service's compatibility response without real MSK data."""
        return self._get("/api/v1/system/master-key")

    def _get(self, path: str) -> dict:
        return self._request("GET", path)

    def _post(self, path: str, payload: dict) -> dict:
        return self._request("POST", path, payload)

    def _request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
    ) -> dict:
        body = (
            json.dumps(payload, ensure_ascii=False).encode("utf-8")
            if payload is not None
            else None
        )
        request = Request(
            f"{self._base_url}{path}",
            data=body,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exception:
            message = _http_error_message(exception)
            raise KeyServiceError(message) from exception
        except (URLError, TimeoutError, OSError) as exception:
            raise KeyServiceError(
                "密钥服务暂不可用",
                status_code=503,
            ) from exception
        except (UnicodeDecodeError, json.JSONDecodeError) as exception:
            raise KeyServiceError("密钥服务返回数据格式异常") from exception
        if not isinstance(result, dict):
            raise KeyServiceError("密钥服务返回数据格式异常")
        return result


def _json_attributes(
    attributes: Mapping[str, str | list[str]],
) -> dict[str, str | list[str]]:
    return {
        key: value if isinstance(value, str) else sorted(value)
        for key, value in attributes.items()
    }


def _decode_base64_field(payload: dict, field: str) -> bytes:
    value = payload.get(field)
    if not isinstance(value, str):
        raise KeyServiceError(f"密钥服务响应缺少字段：{field}")
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as exception:
        raise KeyServiceError(f"密钥服务字段格式异常：{field}") from exception


def _http_error_message(exception: HTTPError) -> str:
    try:
        payload = json.loads(exception.read().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "密钥服务处理失败"
    detail = payload.get("detail") or payload.get("message")
    return str(detail) if detail else "密钥服务处理失败"
