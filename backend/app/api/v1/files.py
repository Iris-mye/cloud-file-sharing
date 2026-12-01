from typing import Annotated
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Path as PathParameter,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser
from app.core.database import get_db
from app.core.result import Result
from app.schemas.file_schema import FileMetadataResponse, FileUploadMetadata
from app.service.file_service import FileService

router = APIRouter(prefix="/files", tags=["文件管理"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/upload",
    response_model=Result[FileMetadataResponse],
    status_code=status.HTTP_201_CREATED,
    summary="上传并混合加密文件",
)
async def upload_file(
    request: Request,
    current_user: CurrentUser,
    db: DatabaseSession,
    file: Annotated[UploadFile, File(description="最大 20MB")],
    metadata: Annotated[FileUploadMetadata, Form()],
) -> Result[FileMetadataResponse]:
    record = await FileService(db).upload(
        current_user,
        file,
        metadata,
        client_ip=client_ip(request),
    )
    return Result.success(
        FileMetadataResponse.from_record(record, current_user.username),
        "文件上传成功",
    )


@router.get(
    "/list",
    response_model=Result[list[FileMetadataResponse]],
    summary="查询当前用户上传的文件",
)
def list_files(
    current_user: CurrentUser,
    db: DatabaseSession,
) -> Result[list[FileMetadataResponse]]:
    records = FileService(db).list_all()
    files = [FileMetadataResponse.model_validate(record) for record in records]
    return Result.success(files)


@router.get(
    "/download/{file_id}",
    response_class=Response,
    summary="解密并下载文件",
    responses={
        200: {"content": {"application/octet-stream": {}}},
        403: {"description": "用户属性不满足访问策略"},
        404: {"description": "文件不存在"},
    },
)
def download_file(
    request: Request,
    current_user: CurrentUser,
    db: DatabaseSession,
    file_id: Annotated[int, PathParameter(gt=0)],
) -> Response:
    download = FileService(db).download(
        current_user,
        file_id,
        client_ip=client_ip(request),
    )
    encoded_name = quote(download.file_name, safe="")
    return Response(
        content=download.content,
        media_type=download.media_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}",
        },
    )


def client_ip(request: Request) -> str | None:
    """Read the direct client address without trusting forwarding headers."""
    return request.client.host if request.client else None
