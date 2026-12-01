import os
from dataclasses import dataclass, field
from pathlib import Path

import oss2
from dotenv import load_dotenv
from oss2.exceptions import NoSuchBucket, NoSuchKey, OssError

from app.core.exceptions import AppException

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


class MinioStorageError(AppException):
    """Raised when object storage cannot complete an operation."""

    def __init__(self) -> None:
        super().__init__(
            "对象存储服务暂不可用",
            status_code=503,
            code=50302,
        )


class MinioObjectNotFoundError(AppException):
    """Raised when an encrypted object is missing from OSS."""

    def __init__(self) -> None:
        super().__init__(
            "文件存储对象不存在",
            status_code=404,
            code=40402,
        )


@dataclass(frozen=True)
class MinioConfig:
    """OSS connection settings loaded from environment variables."""

    endpoint: str
    access_key: str
    secret_key: str = field(repr=False)
    bucket: str
    secure: bool = False
    region: str | None = None

    @classmethod
    def from_environment(cls) -> "MinioConfig":
        """Build OSS configuration without hard-coded credentials."""
        return cls(
            endpoint=required_env("OSS_ENDPOINT"),
            access_key=required_env("OSS_ACCESS_KEY_ID"),
            secret_key=required_env("OSS_ACCESS_KEY_SECRET"),
            bucket=required_env("OSS_BUCKET"),
        )


class MinioStorage:
    """Upload and download encrypted bytes through Alibaba Cloud OSS."""

    def __init__(self, config: MinioConfig) -> None:
        self._bucket_name = config.bucket
        try:
            auth = oss2.Auth(config.access_key, config.secret_key)
            self._bucket = oss2.Bucket(
                auth,
                config.endpoint,
                config.bucket,
            )
        except (ValueError, OSError) as exception:
            raise MinioStorageError() from exception

    @property
    def bucket(self) -> str:
        """Return the configured bucket name."""
        return self._bucket_name

    def upload(
        self,
        object_name: str,
        content: bytes,
        content_type: str = "application/octet-stream",
    ) -> None:
        """Upload encrypted bytes to OSS."""
        try:
            self._bucket.put_object(
                object_name,
                content,
                headers={"Content-Type": content_type},
            )
        except OssError as exception:
            raise MinioStorageError() from exception
        except (ValueError, OSError) as exception:
            raise MinioStorageError() from exception

    def download(self, object_name: str) -> bytes:
        """Download encrypted bytes from OSS."""
        response = None
        try:
            response = self._bucket.get_object(object_name)
            return response.read()
        except (NoSuchKey, NoSuchBucket) as exception:
            raise MinioObjectNotFoundError() from exception
        except OssError as exception:
            raise MinioStorageError() from exception
        except (ValueError, OSError) as exception:
            raise MinioStorageError() from exception
        finally:
            if response is not None:
                response.close()

    def delete(self, object_name: str) -> None:
        """Delete an encrypted OSS object during compensation."""
        try:
            self._bucket.delete_object(object_name)
        except OssError:
            return
        except (ValueError, OSError):
            return

    def get_presigned_download_url(self, object_name: str) -> str:
        """Generate a temporary OSS download URL valid for 15 minutes."""
        try:
            return self._bucket.sign_url("GET", object_name, 900)
        except OssError as exception:
            raise MinioStorageError() from exception
        except (ValueError, OSError) as exception:
            raise MinioStorageError() from exception


def required_env(name: str) -> str:
    """Read a required OSS environment variable."""
    value = os.getenv(name, "").strip()
    if not value:
        raise MinioStorageError()
    return value
