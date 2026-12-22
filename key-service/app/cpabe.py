import base64
import hashlib
import io
import json
import logging
import os
import re
import threading
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

AES_KEY_SIZE = 32
NONCE_SIZE = 12
TAG_SIZE = 16
PAYLOAD_HEADER = b"CPABE1"
POLICY_OPERATORS = re.compile(r"\b(AND|OR)\b")
POLICY_ATTRIBUTE = re.compile(r"\b[A-Z][A-Z0-9_]*\b")
RESERVED_TOKENS = {"AND", "OR"}
LEGACY_MODE = "mock"
SUPPORTED_PAIRING_GROUPS = ("BN254", "SS512")
AUTHORITY_META_FILENAME = "charm_meta.json"
LOGGER = logging.getLogger(__name__)


class CpabeError(Exception):
    """Raised when a CP-ABE operation cannot be completed."""


class CpabeNotReadyError(CpabeError):
    """Raised when the authority keys are not initialized."""


class CpabeAttributeMismatchError(CpabeError):
    """Raised when a private key cannot satisfy the ciphertext policy."""


def attribute_token(key: str, value: str) -> str:
    digest = hashlib.sha256(f"{key}:{value}".encode("utf-8")).hexdigest()[:24]
    return f"{key.upper()}_{digest.upper()}"


def normalize_attributes(attributes: dict[str, Any], user_id: int) -> list[str]:
    tokens: list[str] = []
    for raw_key, raw_value in attributes.items():
        key = str(raw_key).strip()
        if not key or key.lower() == "uid":
            continue
        values = raw_value if isinstance(raw_value, list) else [raw_value]
        for item in values:
            text = str(item).strip()
            if not text:
                continue
            tokens.append(attribute_token(key, text))
    tokens.append(f"UID_{int(user_id)}")
    return tokens


def normalize_policy(policy: str) -> str:
    text = " ".join(str(policy).split())
    if not text:
        raise CpabeError("访问策略为空")
    return POLICY_OPERATORS.sub(lambda match: match.group(1).lower(), text)


def extract_policy_attributes(policy: str) -> list[str]:
    tokens = {token for token in POLICY_ATTRIBUTE.findall(policy) if token not in RESERVED_TOKENS}
    return sorted(tokens)


class CpabeAuthority:
    """Charm-Crypto BSW07 authority backed by persistent pk/mk files."""

    def __init__(self, key_directory: str | None = None, pairing_group: str | None = None) -> None:
        self._directory = Path(key_directory or os.getenv("CPABE_KEY_DIR", "/app/data/cpabe"))
        configured = (
            pairing_group
            or os.getenv("CPABE_PAIRING_GROUP", "BN254")
        ).strip() or "BN254"
        self._configured_group_name = configured
        self._group_name = configured
        self._lock = threading.Lock()
        self._group = None
        self._scheme = None
        self._pk_path = self._directory / "charm_pk.b64"
        self._mk_path = self._directory / "charm_mk.b64"
        self._meta_path = self._directory / AUTHORITY_META_FILENAME
        self._validated = False

    @property
    def group(self):
        if self._group is None:
            from charm.toolbox.pairinggroup import PairingGroup
            self._group = PairingGroup(self._group_name)
        return self._group

    @property
    def scheme(self):
        if self._scheme is None:
            from charm.schemes.abenc.abenc_bsw07 import CPabe_BSW07
            self._scheme = CPabe_BSW07(self.group)
        return self._scheme

    def setup(self) -> None:
        with self._lock:
            if self._pk_path.is_file() and self._mk_path.is_file():
                if not self._validated:
                    self._adopt_persisted_group()
                    self._validated = True
                return
            try:
                public_key, master_key = self.scheme.setup()
            except Exception as exc:  # pragma: no cover
                raise CpabeNotReadyError("CP-ABE系统密钥初始化失败") from exc
            self._directory.mkdir(parents=True, exist_ok=True)
            self._write(self._pk_path, self._encode(public_key), 0o644)
            self._write(self._mk_path, self._encode(master_key), 0o600)
            self._persist_group_metadata()
            self._validated = True

    def _adopt_persisted_group(self) -> None:
        candidates: list[str] = []
        metadata_group = self._read_group_metadata()
        for candidate in (
            metadata_group,
            self._group_name,
            self._configured_group_name,
            *SUPPORTED_PAIRING_GROUPS,
        ):
            if not isinstance(candidate, str):
                continue
            normalized = candidate.strip()
            if normalized and normalized not in candidates:
                candidates.append(normalized)

        for candidate in candidates:
            if not self._probe_group(candidate):
                continue
            if candidate != self._configured_group_name:
                LOGGER.warning(
                    "Persisted CP-ABE authority uses pairing group %s; "
                    "overriding configured CPABE_PAIRING_GROUP=%s",
                    candidate,
                    self._configured_group_name,
                )
            self._group_name = candidate
            self._group = None
            self._scheme = None
            self._persist_group_metadata()
            return

        raise CpabeNotReadyError(
            "持久化CP-ABE权威密钥与当前CPABE_PAIRING_GROUP不兼容；"
            "请检查 /app/data/cpabe 下的 charm_pk.b64、charm_mk.b64 及配对曲线配置"
        )

    def _probe_group(self, group_name: str) -> bool:
        try:
            from charm.core.engine.util import bytesToObject
            from charm.schemes.abenc.abenc_bsw07 import CPabe_BSW07
            from charm.toolbox.pairinggroup import GT, PairingGroup

            group = PairingGroup(group_name)
            scheme = CPabe_BSW07(group)
            public_key = bytesToObject(
                base64.b64decode(self._pk_path.read_text(encoding="utf-8").strip()),
                group,
            )
            master_key = bytesToObject(
                base64.b64decode(self._mk_path.read_text(encoding="utf-8").strip()),
                group,
            )
            attribute = "AUTHORITY_SELF_TEST"
            with redirect_stdout(io.StringIO()):
                private_key = scheme.keygen(public_key, master_key, [attribute])
                kem = group.random(GT)
                ciphertext = scheme.encrypt(public_key, kem, attribute)
                recovered = scheme.decrypt(public_key, private_key, ciphertext)
            return (
                recovered is not False
                and recovered is not None
                and group.serialize(recovered) == group.serialize(kem)
            )
        except Exception:
            return False

    def _read_group_metadata(self) -> str | None:
        try:
            payload = json.loads(self._meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(payload, dict):
            return None
        group_name = payload.get("pairing_group")
        if not isinstance(group_name, str):
            return None
        normalized = group_name.strip()
        return normalized or None

    def _persist_group_metadata(self) -> None:
        payload = json.dumps(
            {"version": 1, "pairing_group": self._group_name},
            separators=(",", ":"),
        )
        try:
            self._write(self._meta_path, payload, 0o644)
        except OSError:
            LOGGER.warning(
                "Unable to write CP-ABE authority metadata at %s",
                self._meta_path,
            )

    def initialized_at(self) -> datetime:
        self.setup()
        return datetime.fromtimestamp(self._mk_path.stat().st_mtime, tz=timezone.utc)

    def public_key_text(self) -> str:
        self.setup()
        return self._pk_path.read_text(encoding="utf-8").strip()

    def master_key_text(self) -> str:
        self.setup()
        return self._mk_path.read_text(encoding="utf-8").strip()

    def keygen(self, user_id: int, attributes: dict[str, Any]) -> str:
        self.setup()
        names = normalize_attributes(attributes, user_id)
        try:
            with redirect_stdout(io.StringIO()):
                private_key = self.scheme.keygen(self._load_pk(), self._load_mk(), names)
        except Exception as exc:
            raise CpabeError("用户私钥签发失败") from exc
        payload = {"uid": int(user_id), "sk": self._encode(private_key)}
        return _b64_text(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    def trace(self, private_key: str) -> int:
        payload = self._load_private_payload(private_key)
        uid = payload.get("uid")
        if not isinstance(uid, int) or uid <= 0:
            raise CpabeError("私钥中未找到有效追踪UID")
        return uid

    def encrypt_key(self, aes_key: bytes, policy: str) -> bytes:
        if len(aes_key) != AES_KEY_SIZE:
            raise CpabeError("AES密钥必须为256位")
        self.setup()
        policy_text = normalize_policy(policy)
        from charm.toolbox.pairinggroup import GT
        try:
            kem = self.group.random(GT)
            with redirect_stdout(io.StringIO()):
                ciphertext = self.scheme.encrypt(self._load_pk(), kem, policy_text)
            ciphertext_bytes = self._object_to_bytes(ciphertext)
            kem_secret = self.group.serialize(kem)
        except Exception as exc:
            raise CpabeError("访问策略加密失败") from exc
        derived = hashlib.sha256(kem_secret).digest()
        nonce = get_random_bytes(NONCE_SIZE)
        cipher = AES.new(derived, AES.MODE_GCM, nonce=nonce)
        cipher.update(PAYLOAD_HEADER)
        wrapped_key, tag = cipher.encrypt_and_digest(aes_key)
        policy_bytes = policy_text.encode("utf-8")
        return (
            PAYLOAD_HEADER
            + len(policy_bytes).to_bytes(2, "big")
            + policy_bytes
            + len(ciphertext_bytes).to_bytes(4, "big")
            + ciphertext_bytes
            + nonce
            + tag
            + wrapped_key
        )

    def decrypt_key(self, payload: bytes, private_key: str) -> bytes:
        legacy = _legacy_aes_key(payload)
        if legacy is not None:
            return legacy
        _, ciphertext_bytes, nonce, tag, wrapped_key = _split_payload(payload)
        sk_value = self._load_private_payload(private_key).get("sk")
        if not isinstance(sk_value, str):
            raise CpabeError("私钥格式不合法")
        user_key = self._bytes_to_object(base64.b64decode(sk_value))
        kem = self._decrypt_kem(user_key, ciphertext_bytes)
        return self._unwrap(kem, nonce, tag, wrapped_key)

    def admin_decrypt_key(self, payload: bytes) -> bytes:
        legacy = _legacy_aes_key(payload)
        if legacy is not None:
            return legacy
        policy_text, ciphertext_bytes, nonce, tag, wrapped_key = _split_payload(payload)
        attributes = extract_policy_attributes(policy_text)
        if not attributes:
            raise CpabeError("密文中未找到可恢复的策略属性")
        try:
            with redirect_stdout(io.StringIO()):
                admin_key = self.scheme.keygen(self._load_pk(), self._load_mk(), attributes)
        except Exception as exc:
            raise CpabeError("管理员恢复私钥生成失败") from exc
        kem = self._decrypt_kem(admin_key, ciphertext_bytes)
        return self._unwrap(kem, nonce, tag, wrapped_key)

    def _decrypt_kem(self, private_key, ciphertext_bytes: bytes):
        try:
            with redirect_stdout(io.StringIO()):
                kem = self.scheme.decrypt(
                    self._load_pk(),
                    private_key,
                    self._bytes_to_object(ciphertext_bytes),
                )
        except Exception as exc:
            raise CpabeAttributeMismatchError("属性不满足访问策略或私钥无效") from exc
        if kem is False or kem is None:
            raise CpabeAttributeMismatchError("属性不满足访问策略或私钥无效")
        return kem

    def _unwrap(self, kem, nonce, tag, wrapped_key) -> bytes:
        derived = hashlib.sha256(self.group.serialize(kem)).digest()
        try:
            cipher = AES.new(derived, AES.MODE_GCM, nonce=nonce)
            cipher.update(PAYLOAD_HEADER)
            return cipher.decrypt_and_verify(wrapped_key, tag)
        except ValueError as exc:
            raise CpabeAttributeMismatchError("AES密钥解封失败") from exc

    def _load_pk(self):
        return self._decode(self._pk_path.read_text(encoding="utf-8").strip())

    def _load_mk(self):
        return self._decode(self._mk_path.read_text(encoding="utf-8").strip())

    def _encode(self, value) -> str:
        return base64.b64encode(self._object_to_bytes(value)).decode("ascii")

    def _decode(self, text: str):
        return self._bytes_to_object(base64.b64decode(text))

    def _object_to_bytes(self, value) -> bytes:
        from charm.core.engine.util import objectToBytes
        return objectToBytes(value, self.group)

    def _bytes_to_object(self, data: bytes):
        from charm.core.engine.util import bytesToObject
        return bytesToObject(data, self.group)

    def _write(self, path: Path, content: str, mode: int) -> None:
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text(content, encoding="utf-8")
        temp.chmod(mode)
        os.replace(temp, path)

    def _load_private_payload(self, private_key: str) -> dict:
        text = (private_key or "").strip()
        candidates = [text]
        try:
            candidates.insert(0, base64.b64decode(text, validate=True).decode("utf-8"))
        except Exception:
            pass
        for candidate in candidates:
            try:
                payload = json.loads(candidate)
            except Exception:
                continue
            if isinstance(payload, dict):
                return payload
        raise CpabeError("私钥格式不合法")


def _b64_text(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _split_payload(payload: bytes):
    header_len = len(PAYLOAD_HEADER)
    if len(payload) < header_len + 2 or not payload.startswith(PAYLOAD_HEADER):
        raise CpabeError("AES密钥密文格式不合法")
    offset = header_len
    policy_len = int.from_bytes(payload[offset:offset + 2], "big")
    offset += 2
    policy_text = payload[offset:offset + policy_len].decode("utf-8")
    offset += policy_len
    ciphertext_len = int.from_bytes(payload[offset:offset + 4], "big")
    offset += 4
    ciphertext_bytes = payload[offset:offset + ciphertext_len]
    offset += ciphertext_len
    nonce = payload[offset:offset + NONCE_SIZE]
    offset += NONCE_SIZE
    tag = payload[offset:offset + TAG_SIZE]
    offset += TAG_SIZE
    wrapped_key = payload[offset:]
    if len(nonce) != NONCE_SIZE or len(tag) != TAG_SIZE or len(wrapped_key) != AES_KEY_SIZE:
        raise CpabeError("AES密钥密文格式不合法")
    return policy_text, ciphertext_bytes, nonce, tag, wrapped_key


def _legacy_aes_key(payload: bytes) -> bytes | None:
    """兼容改造前 mock 版本产生的历史密文。"""
    if payload.startswith(PAYLOAD_HEADER):
        return None
    try:
        data = json.loads(payload.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict) or data.get("mode") != LEGACY_MODE:
        return None
    value = data.get("aes_key")
    if not isinstance(value, str):
        return None
    try:
        key = base64.b64decode(value, validate=True)
    except Exception:
        return None
    return key if len(key) == AES_KEY_SIZE else None


_authority = CpabeAuthority()


def authority() -> CpabeAuthority:
    return _authority
