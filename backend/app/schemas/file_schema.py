from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FileUploadMetadata(BaseModel):
    """Multipart metadata required when uploading a file."""

    access_policy: str = Field(
        min_length=1,
        max_length=2000,
        examples=["(department:研发部) AND (rank:工程师)"],
        description="部门、职级、角色属性组成的 AND/OR 访问策略",
    )


class FileMetadataResponse(BaseModel):
    """File metadata returned by upload and list endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    access_policy: str
    file_size: int
    is_public: bool
    upload_uid: int
    uploader_username: str
    upload_time: datetime

    @classmethod
    def from_record(cls, record, uploader_username: str) -> "FileMetadataResponse":
        """Build a response with uploader identity from a joined query."""
        return cls(
            id=record.id,
            file_name=record.file_name,
            access_policy=record.access_policy,
            file_size=record.file_size,
            is_public=record.is_public,
            upload_uid=record.upload_uid,
            uploader_username=uploader_username,
            upload_time=record.upload_time,
        )


class FileListResponse(BaseModel):
    """Files owned by the current user."""

    files: list[FileMetadataResponse]
    total: int
