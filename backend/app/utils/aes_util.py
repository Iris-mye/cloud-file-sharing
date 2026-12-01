import secrets

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

from app.core.exceptions import AppException

AES_KEY_SIZE = 32
GCM_NONCE_SIZE = 12
GCM_TAG_SIZE = 16
PAYLOAD_HEADER = b"CFAESGCM1"


class AesCryptoError(AppException):
    """Raised when an AES key or encrypted payload is invalid."""

    def __init__(self) -> None:
        super().__init__(
            "文件加解密失败或密文完整性校验未通过",
            status_code=500,
            code=50002,
        )


class AesGcmCipher:
    """AES-256-GCM authenticated encryption utility."""

    @staticmethod
    def generate_key() -> bytes:
        """Generate a cryptographically random 256-bit AES key."""
        return secrets.token_bytes(AES_KEY_SIZE)

    @staticmethod
    def encrypt(plaintext: bytes, key: bytes) -> bytes:
        """Encrypt bytes and prefix nonce and authentication tag."""
        validate_key(key)
        nonce = get_random_bytes(GCM_NONCE_SIZE)
        cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
        ciphertext, tag = cipher.encrypt_and_digest(plaintext)
        return PAYLOAD_HEADER + nonce + tag + ciphertext

    @staticmethod
    def decrypt(payload: bytes, key: bytes) -> bytes:
        """Verify and decrypt an encrypted file payload."""
        validate_key(key)
        minimum_size = len(PAYLOAD_HEADER) + GCM_NONCE_SIZE + GCM_TAG_SIZE
        if len(payload) < minimum_size or not payload.startswith(PAYLOAD_HEADER):
            raise AesCryptoError()

        offset = len(PAYLOAD_HEADER)
        nonce = payload[offset : offset + GCM_NONCE_SIZE]
        tag_start = offset + GCM_NONCE_SIZE
        tag = payload[tag_start : tag_start + GCM_TAG_SIZE]
        ciphertext = payload[tag_start + GCM_TAG_SIZE :]
        try:
            cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
            return cipher.decrypt_and_verify(ciphertext, tag)
        except ValueError as exception:
            raise AesCryptoError() from exception


def validate_key(key: bytes) -> None:
    """Ensure the supplied AES key has exactly 256 bits."""
    if len(key) != AES_KEY_SIZE:
        raise AesCryptoError()
