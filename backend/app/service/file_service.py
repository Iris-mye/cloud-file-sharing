import os
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    AppException,
    CpabePolicyError,
)
from app.models.file import FileRecord
from app.modules.user.models import SystemRole, User
from app.schemas.file_schema import FileUploadMetadata
from app.schemas.log_schema import OperationType
from app.utils.aes_util import AesGcmCipher
from app.utils.cpabe_cli import (
    PUBLIC_ACCESS_POLICY,
    attribute_token,
)
from app.service.key_service_client import KeyServiceClient
from app.utils.abe_utils import parse_policy_token as validate_policy_token
from app.utils.minio_util import MinioConfig, MinioStorage
from app.service.log_service import LogService
from app.service.revoke_service import (
    AttributeRevocationService,
    RevokedAttributeAccessError,
)

SUPPORTED_ATTRIBUTES = frozenset(
    {"department", "rank", "role", "proj", "secret"}
)
OPERATOR_PRECEDENCE = {"OR": 1, "AND": 2}


class FileValidationError(AppException):
    """Raised when an upload does not satisfy file constraints."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=422, code=42202)


class StoredFileNotFoundError(AppException):
    """Raised when file metadata does not exist."""

    def __init__(self) -> None:
        super().__init__("文件不存在", status_code=404, code=40401)


class FileAccessDeniedError(AppException):
    """Raised when current user attributes cannot satisfy file policy."""

    def __init__(self) -> None:
        super().__init__(
            "属性不满足访问策略，无法解密下载",
            status_code=403,
            code=40300,
        )


class FileProcessingError(AppException):
    """Raised when server-side file processing fails."""

    def __init__(self) -> None:
        super().__init__("文件处理失败", status_code=500, code=50003)


@dataclass(frozen=True)
class PolicyCondition:
    """One department, rank, or role equality condition."""

    key: str
    value: str

    @property
    def abe_token(self) -> str:
        return attribute_token(self.key, self.value)


@dataclass(frozen=True)
class CompiledPolicy:
    """Application-checkable policy and its cpabe expression."""

    postfix: tuple[PolicyCondition | str, ...]
    cpabe_expression: str

    def is_satisfied_by(
        self,
        attributes: Mapping[str, str | set[str]],
    ) -> bool:
        """Evaluate the parsed policy against current user attributes."""
        stack: list[bool] = []
        for token in self.postfix:
            if isinstance(token, PolicyCondition):
                current = attributes.get(token.key)
                matches = (
                    token.value in current
                    if isinstance(current, set)
                    else current == token.value
                )
                stack.append(matches)
                continue
            if len(stack) < 2:
                raise CpabePolicyError()
            right = stack.pop()
            left = stack.pop()
            stack.append(left and right if token == "AND" else left or right)
        return stack == [True]


@dataclass(frozen=True)
class DownloadPayload:
    """Decrypted file bytes and response metadata."""

    file_name: str
    content: bytes
    media_type: str


@dataclass(frozen=True)
class FileListEntry:
    """File metadata joined with uploader identity."""

    id: int
    file_name: str
    access_policy: str
    file_size: int
    is_public: bool
    upload_uid: int
    uploader_username: str
    upload_time: datetime


class FileService:
    """Upload, list, decrypt, and download files."""

    def __init__(
        self,
        db: Session,
        aes_cipher: AesGcmCipher | None = None,
        key_service_client: KeyServiceClient | None = None,
        storage: MinioStorage | None = None,
    ) -> None:
        self._db = db
        self._aes = aes_cipher or AesGcmCipher()
        self._key_service = key_service_client
        self._storage = storage
        self._max_upload_bytes = positive_int_env(
            "MAX_UPLOAD_SIZE_BYTES",
            20 * 1024 * 1024,
        )

    async def upload(
        self,
        user: User,
        upload: UploadFile,
        metadata: FileUploadMetadata,
        client_ip: str | None = None,
    ) -> FileRecord:
        """Encrypt, store, and persist one uploaded file."""
        normalized_policy = metadata.access_policy.strip().upper()
        is_public = normalized_policy == PUBLIC_ACCESS_POLICY
        policy = None if is_public else AccessPolicyParser(metadata.access_policy).compile()
        file_name = safe_file_name(upload.filename)
        plaintext = await read_upload(upload, self._max_upload_bytes)
        aes_key = self._aes.generate_key()
        encrypted_bytes = self._aes.encrypt(plaintext, aes_key)
        abe_ciphertext = self.key_service.encrypt_aes_key(
            aes_key,
            PUBLIC_ACCESS_POLICY if is_public else policy.cpabe_expression,
        )
        object_name = f"{user.id}/{uuid.uuid4().hex}.bin"
        bucket = self.storage.bucket
        self.storage.upload(object_name, encrypted_bytes)
        record = self._save_record(
            user=user,
            file_name=file_name,
            object_name=object_name,
            bucket=bucket,
            abe_ciphertext=abe_ciphertext,
            access_policy=metadata.access_policy,
            file_size=len(plaintext),
            is_public=is_public,
        )
        LogService.record(
            actor=user,
            operation_type=OperationType.UPLOAD,
            target_id=record.id,
            client_ip=client_ip,
            remark=f"上传文件：{record.file_name}",
        )
        return record

    def list_all(self) -> list[FileListEntry]:
        """Return all file metadata with uploader names for logged-in users."""
        statement = (
            select(FileRecord, User.username)
            .join(User, User.id == FileRecord.upload_uid)
            .order_by(FileRecord.upload_time.desc(), FileRecord.id.desc())
        )
        return [
            FileListEntry(
                id=record.id,
                file_name=record.file_name,
                access_policy=record.access_policy,
                file_size=record.file_size,
                is_public=record.is_public,
                upload_uid=record.upload_uid,
                uploader_username=username,
                upload_time=record.upload_time,
            )
            for record, username in self._db.execute(statement).all()
        ]

    def download(
        self,
        user: User,
        file_id: int,
        client_ip: str | None = None,
    ) -> DownloadPayload:
        """Check policy, decrypt the AES key, and decrypt the MinIO object."""
        record = self._db.get(FileRecord, file_id)
        if record is None:
            raise StoredFileNotFoundError()
        try:
            aes_key = self._decrypt_aes_key(record, user)
        except (FileAccessDeniedError, RevokedAttributeAccessError) as exception:
            LogService.record(
                actor=user,
                operation_type=OperationType.DOWNLOAD,
                target_id=record.id,
                client_ip=client_ip,
                remark=f"下载被拒绝：{record.file_name} · {exception.message}",
            )
            raise
        encrypted_bytes = self.storage.download(record.minio_object_name)
        plaintext = self._aes.decrypt(encrypted_bytes, aes_key)
        payload = DownloadPayload(
            file_name=record.file_name,
            content=plaintext,
            media_type=guess_media_type(record.file_name),
        )
        LogService.record(
            actor=user,
            operation_type=OperationType.DOWNLOAD,
            target_id=record.id,
            client_ip=client_ip,
            remark=f"下载文件：{record.file_name}",
        )
        return payload

    def _decrypt_aes_key(self, record: FileRecord, user: User) -> bytes:
        """Use registration policy except for public/admin recovery branches."""
        if record.is_public or user.system_role == SystemRole.ADMIN:
            return self.key_service.admin_decrypt_key(record.cipher_aes_key)
        revocation_service = AttributeRevocationService(self._db)
        original_attributes = revocation_service.original_attributes(user)
        attributes, has_revocations = revocation_service.effective_attributes(user)
        policy = AccessPolicyParser(record.access_policy).compile()
        if not policy.is_satisfied_by(attributes):
            if has_revocations and policy.is_satisfied_by(original_attributes):
                raise RevokedAttributeAccessError()
            raise FileAccessDeniedError()
        return self.key_service.decrypt_aes_key(
            record.cipher_aes_key,
            user.abe_private_key,
        )

    @property
    def key_service(self) -> KeyServiceClient:
        """Create the configured key-service client on first use."""
        if self._key_service is None:
            self._key_service = KeyServiceClient()
        return self._key_service

    @property
    def storage(self) -> MinioStorage:
        if self._storage is None:
            config = MinioConfig.from_environment()
            self._storage = MinioStorage(config)
        return self._storage

    def _save_record(
        self,
        user: User,
        file_name: str,
        object_name: str,
        bucket: str,
        abe_ciphertext: bytes,
        access_policy: str,
        file_size: int,
        is_public: bool,
    ) -> FileRecord:
        record = FileRecord(
            file_name=file_name,
            minio_object_name=object_name,
            minio_bucket=bucket,
            cipher_aes_key=abe_ciphertext,
            access_policy=access_policy,
            file_size=file_size,
            is_public=is_public,
            upload_uid=user.id,
        )
        self._db.add(record)
        try:
            self._db.commit()
            self._db.refresh(record)
            return record
        except SQLAlchemyError:
            self._db.rollback()
            self.storage.delete(object_name)
            raise


class AccessPolicyParser:
    """Parse a constrained attribute policy without using eval."""

    def __init__(self, expression: str) -> None:
        self._expression = expression

    def compile(self) -> CompiledPolicy:
        """Convert infix policy text into application and cpabe forms."""
        tokens = self._tokenize()
        postfix, cpabe_parts = self._to_postfix(tokens)
        return CompiledPolicy(
            postfix=tuple(postfix),
            cpabe_expression=" ".join(cpabe_parts),
        )

    def _tokenize(self) -> list[PolicyCondition | str]:
        normalized = self._expression.replace("(", " ( ").replace(")", " ) ")
        raw_tokens = normalized.split()
        if not raw_tokens:
            raise CpabePolicyError()
        return [parse_policy_token(token) for token in raw_tokens]

    def _to_postfix(
        self,
        tokens: list[PolicyCondition | str],
    ) -> tuple[list[PolicyCondition | str], list[str]]:
        output: list[PolicyCondition | str] = []
        operators: list[str] = []
        cpabe_parts: list[str] = []
        previous_is_operand = False
        for token in tokens:
            previous_is_operand = process_policy_token(
                token,
                output,
                operators,
                cpabe_parts,
                previous_is_operand,
            )
        finalize_policy_operators(output, operators, previous_is_operand)
        return output, cpabe_parts


def finalize_policy_operators(
    output: list[PolicyCondition | str],
    operators: list[str],
    previous_is_operand: bool,
) -> None:
    """Flush remaining operators after the final policy operand."""
    if not previous_is_operand:
        raise CpabePolicyError()
    while operators:
        operator = operators.pop()
        if operator == "(":
            raise CpabePolicyError()
        output.append(operator)


def process_policy_token(
    token: PolicyCondition | str,
    output: list[PolicyCondition | str],
    operators: list[str],
    cpabe_parts: list[str],
    previous_is_operand: bool,
) -> bool:
    """Push one parsed policy token into shunting-yard state."""
    if isinstance(token, PolicyCondition):
        if previous_is_operand:
            raise CpabePolicyError()
        output.append(token)
        cpabe_parts.append(token.abe_token)
        return True
    if token == "(":
        if previous_is_operand:
            raise CpabePolicyError()
        operators.append(token)
        cpabe_parts.append(token)
        return False
    if token == ")":
        close_policy_group(output, operators, cpabe_parts, previous_is_operand)
        return True
    if not previous_is_operand:
        raise CpabePolicyError()
    push_operator(token, output, operators)
    cpabe_parts.append(token.lower())
    return False


def close_policy_group(
    output: list[PolicyCondition | str],
    operators: list[str],
    cpabe_parts: list[str],
    previous_is_operand: bool,
) -> None:
    """Close the current policy group."""
    if not previous_is_operand or "(" not in operators:
        raise CpabePolicyError()
    while operators and operators[-1] != "(":
        output.append(operators.pop())
    operators.pop()
    cpabe_parts.append(")")


def push_operator(
    operator: str,
    output: list[PolicyCondition | str],
    operators: list[str],
) -> None:
    """Push an AND/OR operator by precedence."""
    while operators and operators[-1] != "(":
        top = operators[-1]
        if OPERATOR_PRECEDENCE[top] < OPERATOR_PRECEDENCE[operator]:
            break
        output.append(operators.pop())
    operators.append(operator)


def parse_policy_token(raw_token: str) -> PolicyCondition | str:
    """Parse one attribute condition, parenthesis, or operator."""
    validate_policy_token(raw_token)
    operator = raw_token.upper()
    if operator in {"AND", "OR"}:
        return operator
    if raw_token in {"(", ")"}:
        return raw_token
    key, separator, value = raw_token.partition(":")
    if separator != ":" or key.lower() not in SUPPORTED_ATTRIBUTES or not value:
        raise CpabePolicyError()
    return PolicyCondition(key=key.lower(), value=value)


async def read_upload(upload: UploadFile, maximum_bytes: int) -> bytes:
    """Read an upload once and enforce its size limit."""
    try:
        content = await upload.read(maximum_bytes + 1)
    except OSError as exception:
        raise FileProcessingError() from exception
    if len(content) > maximum_bytes:
        limit_megabytes = maximum_bytes // (1024 * 1024)
        raise FileValidationError(f"文件大小不能超过 {limit_megabytes}MB")
    return content


def safe_file_name(file_name: str | None) -> str:
    """Remove directory components and validate a display file name."""
    normalized = Path(file_name or "").name.strip()
    if not normalized:
        raise FileValidationError("文件名不能为空")
    return normalized[:255]


def guess_media_type(file_name: str) -> str:
    """Return a safe generic media type when no stored MIME type exists."""
    suffix = Path(file_name).suffix.lower()
    return {
        ".txt": "text/plain",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }.get(suffix, "application/octet-stream")


def positive_int_env(name: str, default: int) -> int:
    """Read a positive file-limit setting from the environment."""
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exception:
        raise FileValidationError(f"{name} 配置不合法") from exception
    if value <= 0:
        raise FileValidationError(f"{name} 配置不合法")
    return value
