from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.result import Result
from app.schemas.system_schema import SystemAttributeResponse
from app.service.system_attribute_service import SystemAttributeService

router = APIRouter(prefix="/attributes", tags=["属性字典"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get(
    "/options",
    response_model=Result[list[SystemAttributeResponse]],
    summary="获取启用中的属性选项",
)
def list_attribute_options(
    db: DatabaseSession,
) -> Result[list[SystemAttributeResponse]]:
    records = SystemAttributeService(db).list_enabled()
    return Result.success(
        [SystemAttributeResponse.model_validate(record) for record in records]
    )
