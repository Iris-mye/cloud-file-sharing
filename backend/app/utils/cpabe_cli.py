import base64
import hashlib
import io
import json
import os
import re
import threading
from collections.abc import Mapping, Sequence
from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from dotenv import load_dotenv

from app.core.exceptions import AppException, CpabePolicyError
from app.utils.aes_util import AES_KEY_SIZE

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

KEY_PAYLOAD_HEADER = b"CHARM-BSW07-KEM1"
KEY_PAYLOAD_NONCE_SIZE = 12
KEY_PAYLOAD_TAG_SIZE = 16
KEY_PAYLOAD_LENGTH_SIZE = 4
AUTHORITY_LOCK = threading.Lock()
PUBLIC_ACCESS_POLICY = "PUBLIC"
PUBLIC_CPABE_POLICY = "AUTHENTICATED"
UID_TRACKING_PATTERN = re.compile(r"^UID_([1-9][0-9]*)$")


class CpabeKeyNotInitializedError(AppException):
    """Raised when global CP-ABE keys have not been initialized."""

    def __init__(self) -> None:
        super().__init__(
            "CP-ABE 系统密钥未初始化，请先执行 setup()",
            status_code=503,
            code=50303,
        )


class CpabeAttributeMismatchError(AppException):
    """Raised when the supplied private key cannot satisfy the policy."""

    def __init__(self) -> None:
        super().__init__(
            "用户属性不匹配或私钥无效，无法解密密文",
            status_code=403,
            code=40300,
        )


class CpabeCryptoSchemeError(AppException):
    """Raised when Charm-Crypto cannot complete an encryption operation."""

    def __init__(self) -> None:
        super().__init__(
            "Charm-Crypto CP-ABE 操作失败",
            status_code=502,
            code=50201,
        )


@dataclass(frozen=True)
class CpabeConfig:
    """Configuration for Charm-Crypto authority-key persistence."""

    key_directory: Path
    pairing_group: str

    @classmethod
    def from_environment(cls) -> "CpabeConfig":
        """Load Charm-Crypto settings from environment variables."""
        return cls(
            key_directory=Path(required_env("CPABE_KEY_DIR")),
            pairing_group=os.getenv("CPABE_PAIRING_GROUP", "BN254").strip(),
        )


class CpabeFileService:
    """Bethencourt BSW07 CP-ABE implementation backed by Charm-Crypto."""

    def __init__(self, config: CpabeConfig) -> None:
        self._config = config
        self._group = None
        self._scheme = None
        self._public_key_path = config.key_directory / "charm_pk.json"
        self._master_key_path = config.key_directory / "charm_mk.json"

    def setup(self) -> tuple[bytes, bytes]:
        """Initialize and persist global public key pk and master key mk once."""
        with AUTHORITY_LOCK:
            public_key = self._read_existing_key(self._public_key_path)
            master_key = self._read_existing_key(self._master_key_path)
            if public_key is not None and master_key is not None:
                return public_key, master_key
            if public_key is not None or master_key is not None:
                raise CpabeKeyNotInitializedError()
            return self._create_authority()

    def keygen(self, attributes: Mapping[str, str] | Sequence[str]) -> bytes:
        """Generate and serialize one user private key sk from attributes."""
        public_key = self._load_public_key()
        master_key = self._load_master_key()
        attribute_names = normalize_attributes(attributes)
        private_key = self._cpabe.keygen(public_key, master_key, attribute_names)
        return self._serialize(private_key)

    def encrypt_key(self, aes_key: bytes, access_policy: str) -> bytes:
        """Encrypt an AES-256 key through BSW07 key encapsulation."""
        validate_aes_key(aes_key)
        normalized_policy = access_policy.strip().upper()
        if not normalized_policy:
            raise CpabePolicyError()
        if normalized_policy == PUBLIC_ACCESS_POLICY:
            access_policy = PUBLIC_CPABE_POLICY
        public_key = self._load_public_key()
        kem_element = self._group.random(self._gt_type)
        try:
            abe_ciphertext = self._cpabe.encrypt(
                public_key,
                kem_element,
                access_policy,
            )
        except Exception as exception:
            if "policy" in str(exception).lower():
                raise CpabePolicyError() from exception
            raise CpabeCryptoSchemeError() from exception
        return wrap_aes_key(
            aes_key,
            self._group.serialize(kem_element),
            self._serialize(abe_ciphertext),
        )

    def decrypt_key(self, ciphertext: bytes, private_key: bytes) -> bytes:
        """Decrypt an AES key with one user's serialized BSW07 private key."""
        if not private_key:
            raise CpabeKeyNotInitializedError()
        public_key = self._load_public_key()
        abe_ciphertext, wrapped_key, nonce, tag = unwrap_payload(ciphertext)
        user_private_key = self._deserialize(private_key)
        try:
            with redirect_stdout(io.StringIO()):
                recovered_kem = self._cpabe.decrypt(
                    public_key,
                    user_private_key,
                    self._deserialize(abe_ciphertext),
                )
        except Exception as exception:
            raise CpabeAttributeMismatchError() from exception
        if recovered_kem is False:
            raise CpabeAttributeMismatchError()
        try:
            recovered_secret = self._group.serialize(recovered_kem)
        except Exception as exception:
            raise CpabeAttributeMismatchError() from exception
        return decrypt_wrapped_key(wrapped_key, nonce, tag, recovered_secret)

    def admin_decrypt_key(self, ciphertext: bytes) -> bytes:
        """Recover an AES key with a temporary policy-satisfying authority key."""
        public_key = self._load_public_key()
        master_key = self._load_master_key()
        abe_ciphertext, wrapped_key, nonce, tag = unwrap_payload(ciphertext)
        ciphertext_object = self._deserialize(abe_ciphertext)
        policy = str(ciphertext_object.get("policy", ""))
        attributes = extract_policy_attributes(policy)
        if not attributes:
            raise CpabeCryptoSchemeError()
        authority_key = self._cpabe.keygen(public_key, master_key, attributes)
        try:
            with redirect_stdout(io.StringIO()):
                recovered_kem = self._cpabe.decrypt(
                    public_key,
                    authority_key,
                    ciphertext_object,
                )
        except Exception as exception:
            raise CpabeCryptoSchemeError() from exception
        if recovered_kem is False:
            raise CpabeCryptoSchemeError()
        recovered_secret = self._group.serialize(recovered_kem)
        return decrypt_wrapped_key(wrapped_key, nonce, tag, recovered_secret)

    def authority_info(self) -> dict[str, str | datetime]:
        """Return public key and masked master-key initialization metadata."""
        self.setup()
        try:
            public_key = self._public_key_path.read_text(encoding="utf-8")
            master_key = self._master_key_path.read_text(encoding="utf-8")
            initialized_at = datetime.fromtimestamp(
                self._master_key_path.stat().st_mtime,
                tz=timezone.utc,
            )
        except OSError as exception:
            raise CpabeKeyNotInitializedError() from exception
        return {
            "public_key": public_key,
            "master_key_masked": mask_secret(master_key),
            "initialized_at": initialized_at,
            "pairing_group": self._config.pairing_group,
        }

    def reveal_master_key(self) -> str:
        """Return the master key only for an explicit administrator request."""
        self.setup()
        try:
            return self._master_key_path.read_text(encoding="utf-8")
        except OSError as exception:
            raise CpabeKeyNotInitializedError() from exception

    def encrypt_aes_key(self, aes_key: bytes, access_policy: str) -> bytes:
        """Compatibility wrapper used by the existing upload service."""
        return self.encrypt_key(aes_key, access_policy)

    def decrypt_aes_key(self, ciphertext: bytes, private_key: bytes) -> bytes:
        """Compatibility wrapper used by the existing download service."""
        return self.decrypt_key(ciphertext, private_key)

    @property
    def _cpabe(self):
        """Lazily create the Charm BSW07 scheme and pairing group."""
        if self._scheme is None:
            try:
                from charm.schemes.abenc.abenc_bsw07 import CPabe_BSW07
                from charm.toolbox.pairinggroup import GT, PairingGroup

                self._group = PairingGroup(self._config.pairing_group)
                self._gt_type = GT
                self._scheme = CPabe_BSW07(self._group)
            except Exception as exception:
                raise CpabeKeyNotInitializedError() from exception
        return self._scheme

    def _create_authority(self) -> tuple[bytes, bytes]:
        """Create global keys and persist them atomically."""
        public_key, master_key = self._cpabe.setup()
        public_bytes = self._serialize(public_key)
        master_bytes = self._serialize(master_key)
        self._write_key(self._public_key_path, public_bytes, 0o644)
        self._write_key(self._master_key_path, master_bytes, 0o600)
        return public_bytes, master_bytes

    def _load_public_key(self):
        """Load and deserialize the global public key."""
        public_key = self._read_existing_key(self._public_key_path)
        if public_key is None:
            self.setup()
            public_key = self._read_existing_key(self._public_key_path)
        if public_key is None:
            raise CpabeKeyNotInitializedError()
        return self._deserialize(public_key)

    def _load_master_key(self):
        """Load and deserialize the global master key."""
        master_key = self._read_existing_key(self._master_key_path)
        if master_key is None:
            self.setup()
            master_key = self._read_existing_key(self._master_key_path)
        if master_key is None:
            raise CpabeKeyNotInitializedError()
        return self._deserialize(master_key)

    def _serialize(self, value: Any) -> bytes:
        """Serialize Charm objects without Python pickle."""
        encoded = encode_structure(value, self._group)
        return json.dumps(encoded, separators=(",", ":")).encode("utf-8")

    def _deserialize(self, value: bytes):
        """Deserialize a JSON-encoded Charm object."""
        try:
            _ = self._cpabe
            encoded = json.loads(value.decode("utf-8"))
            return decode_structure(encoded, self._group)
        except Exception as exception:
            raise CpabeKeyNotInitializedError() from exception

    @staticmethod
    def _read_existing_key(path: Path) -> bytes | None:
        """Read a persisted key file when it exists."""
        try:
            return path.read_bytes() if path.is_file() else None
        except OSError as exception:
            raise CpabeKeyNotInitializedError() from exception

    @staticmethod
    def _write_key(path: Path, content: bytes, mode: int) -> None:
        """Atomically persist one sensitive key file with restricted mode."""
        try:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            temporary_path = path.with_suffix(f"{path.suffix}.tmp")
            temporary_path.write_bytes(content)
            temporary_path.chmod(mode)
            os.replace(temporary_path, path)
        except OSError as exception:
            raise CpabeKeyNotInitializedError() from exception


def setup() -> tuple[bytes, bytes]:
    """Initialize module-level Charm authority keys once."""
    return CpabeFileService(CpabeConfig.from_environment()).setup()


def keygen(attributes: Mapping[str, str] | Sequence[str]) -> bytes:
    """Generate one user private key with module-level configuration."""
    return CpabeFileService(CpabeConfig.from_environment()).keygen(attributes)


def encrypt_key(aes_key: bytes, access_policy: str) -> bytes:
    """Encrypt one AES key with module-level configuration."""
    return CpabeFileService(CpabeConfig.from_environment()).encrypt_key(
        aes_key,
        access_policy,
    )


def decrypt_key(ciphertext: bytes, private_key: bytes) -> bytes:
    """Decrypt one AES key with module-level configuration."""
    return CpabeFileService(CpabeConfig.from_environment()).decrypt_key(
        ciphertext,
        private_key,
    )


def normalize_attributes(
    attributes: Mapping[str, str] | Sequence[str],
) -> list[str]:
    """Convert department/rank/role values into CP-ABE-safe attributes."""
    if isinstance(attributes, Mapping):
        return [attribute_token(key, value) for key, value in attributes.items()]
    normalized = [str(attribute).strip().upper() for attribute in attributes]
    if not normalized or any(not attribute for attribute in normalized):
        raise CpabeKeyNotInitializedError()
    return normalized


def attribute_token(key: str, value: str) -> str:
    """Create an uppercase ASCII attribute name accepted by Charm policies."""
    if key.strip().lower() == "uid":
        return uid_tracking_token(value)
    digest = hashlib.sha256(f"{key}:{value}".encode("utf-8")).hexdigest()[:24]
    return f"{key.upper()}_{digest.upper()}"


def uid_tracking_token(user_id: int | str) -> str:
    """Build the non-policy tracking attribute embedded in a private key."""
    normalized = str(user_id).strip()
    if not normalized.isdigit() or int(normalized) <= 0:
        raise ValueError("追踪用户ID不合法")
    return f"UID_{int(normalized)}"


def extract_tracking_uid(private_key_text: str) -> int:
    """Extract the private-key tracking uid without deserializing the key."""
    try:
        encoded_key = json.loads(private_key_text)
    except (TypeError, json.JSONDecodeError) as exception:
        raise ValueError("私钥文本不是有效的序列化格式") from exception

    tracked_ids = {
        int(match.group(1))
        for value in iter_json_strings(encoded_key)
        if (match := UID_TRACKING_PATTERN.fullmatch(value))
    }
    if len(tracked_ids) != 1:
        raise ValueError("私钥中未找到唯一的追踪UID")
    return tracked_ids.pop()


def iter_json_strings(value: Any):
    """Yield all strings from a JSON-compatible value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from iter_json_strings(key)
            yield from iter_json_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from iter_json_strings(item)


def extract_policy_attributes(policy: str) -> list[str]:
    """Extract all attribute names from an AND/OR CP-ABE policy."""
    reserved = {"AND", "OR", "OF"}
    return sorted(
        {
            token
            for token in re.findall(r"\b[A-Z][A-Z0-9_]*\b", policy)
            if token not in reserved
        }
    )


def mask_secret(secret: str) -> str:
    """Expose only short prefixes and suffixes of a sensitive key."""
    visible_prefix = secret[:16]
    visible_suffix = secret[-12:] if len(secret) > 28 else ""
    return f"{visible_prefix}......{visible_suffix}"


def wrap_aes_key(
    aes_key: bytes,
    kem_secret: bytes,
    abe_ciphertext: bytes,
) -> bytes:
    """Wrap the AES key with a key derived from the CP-ABE KEM secret."""
    derived_key = hashlib.sha256(kem_secret).digest()
    nonce = get_random_bytes(KEY_PAYLOAD_NONCE_SIZE)
    cipher = AES.new(derived_key, AES.MODE_GCM, nonce=nonce)
    cipher.update(KEY_PAYLOAD_HEADER)
    wrapped_key, tag = cipher.encrypt_and_digest(aes_key)
    length_bytes = len(abe_ciphertext).to_bytes(KEY_PAYLOAD_LENGTH_SIZE, "big")
    return KEY_PAYLOAD_HEADER + length_bytes + abe_ciphertext + nonce + tag + wrapped_key


def unwrap_payload(
    payload: bytes,
) -> tuple[bytes, bytes, bytes, bytes]:
    """Split the CP-ABE ciphertext and AES-wrapped key payload."""
    minimum_size = (
        len(KEY_PAYLOAD_HEADER)
        + KEY_PAYLOAD_LENGTH_SIZE
        + KEY_PAYLOAD_NONCE_SIZE
        + KEY_PAYLOAD_TAG_SIZE
        + AES_KEY_SIZE
    )
    if len(payload) < minimum_size or not payload.startswith(KEY_PAYLOAD_HEADER):
        raise CpabeAttributeMismatchError()
    offset = len(KEY_PAYLOAD_HEADER)
    ciphertext_length = int.from_bytes(
        payload[offset : offset + KEY_PAYLOAD_LENGTH_SIZE],
        "big",
    )
    ciphertext_start = offset + KEY_PAYLOAD_LENGTH_SIZE
    ciphertext_end = ciphertext_start + ciphertext_length
    nonce_end = ciphertext_end + KEY_PAYLOAD_NONCE_SIZE
    tag_end = nonce_end + KEY_PAYLOAD_TAG_SIZE
    if ciphertext_end > len(payload) or tag_end + AES_KEY_SIZE != len(payload):
        raise CpabeAttributeMismatchError()
    return (
        payload[ciphertext_start:ciphertext_end],
        payload[tag_end:],
        payload[ciphertext_end:nonce_end],
        payload[nonce_end:tag_end],
    )


def decrypt_wrapped_key(
    wrapped_key: bytes,
    nonce: bytes,
    tag: bytes,
    kem_secret: bytes,
) -> bytes:
    """Unwrap the original AES key after CP-ABE decryption succeeds."""
    derived_key = hashlib.sha256(kem_secret).digest()
    try:
        cipher = AES.new(derived_key, AES.MODE_GCM, nonce=nonce)
        cipher.update(KEY_PAYLOAD_HEADER)
        return cipher.decrypt_and_verify(wrapped_key, tag)
    except ValueError as exception:
        raise CpabeAttributeMismatchError() from exception


def encode_structure(value: Any, group) -> Any:
    """Encode Charm elements and Python containers as JSON-safe data."""
    if isinstance(value, dict):
        return {
            "type": "dict",
            "value": [[encode_structure(k, group), encode_structure(v, group)]
                      for k, v in value.items()],
        }
    if isinstance(value, (list, tuple)):
        kind = "list" if isinstance(value, list) else "tuple"
        return {
            "type": kind,
            "value": [encode_structure(item, group) for item in value],
        }
    if isinstance(value, str):
        return {"type": "str", "value": value}
    if isinstance(value, bytes):
        return {"type": "bytes", "value": base64.b64encode(value).decode("ascii")}
    if value is None or isinstance(value, (bool, int, float)):
        return {"type": "json", "value": value}
    encoded = base64.b64encode(group.serialize(value)).decode("ascii")
    return {"type": "group", "value": encoded}


def decode_structure(value: Any, group) -> Any:
    """Decode JSON-safe data back into Charm elements and containers."""
    kind = value["type"]
    if kind == "dict":
        return {
            decode_structure(key, group): decode_structure(item, group)
            for key, item in value["value"]
        }
    if kind == "list":
        return [decode_structure(item, group) for item in value["value"]]
    if kind == "tuple":
        return tuple(decode_structure(item, group) for item in value["value"])
    if kind == "str":
        return value["value"]
    if kind == "bytes":
        return base64.b64decode(value["value"])
    if kind == "json":
        return value["value"]
    if kind == "group":
        return group.deserialize(base64.b64decode(value["value"]))
    raise ValueError("Unsupported CP-ABE serialization type")


def validate_aes_key(aes_key: bytes) -> None:
    """Ensure the wrapped value is an AES-256 key."""
    if len(aes_key) != AES_KEY_SIZE:
        raise CpabeCryptoSchemeError()


def required_env(name: str) -> str:
    """Read a required CP-ABE key-storage environment variable."""
    value = os.getenv(name, "").strip()
    if not value:
        raise CpabeKeyNotInitializedError()
    return value
