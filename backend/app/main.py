import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.result import Result

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="CP-ABE 与 AES 混合加密云文件共享系统",
    )
    application.include_router(api_router, prefix=settings.api_prefix)
    register_exception_handlers(application)
    return application


def register_exception_handlers(application: FastAPI) -> None:
    """Register handlers that keep every error response uniform."""

    @application.exception_handler(AppException)
    async def handle_app_exception(
        _request: Request,
        exception: AppException,
    ) -> JSONResponse:
        return error_response(
            status_code=exception.status_code,
            code=exception.code,
            message=exception.message,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        _request: Request,
        exception: RequestValidationError,
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in item["loc"]),
                "message": item["msg"],
            }
            for item in exception.errors()
        ]
        return error_response(
            status_code=422,
            code=42200,
            message="请求参数校验失败",
            data=details,
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request,
        exception: StarletteHTTPException,
    ) -> JSONResponse:
        return error_response(
            status_code=exception.status_code,
            code=exception.status_code * 100,
            message=str(exception.detail),
        )

    @application.exception_handler(SQLAlchemyError)
    async def handle_database_exception(
        _request: Request,
        exception: SQLAlchemyError,
    ) -> JSONResponse:
        logger.exception(
            "Database operation failed: %s: %s",
            type(exception).__name__,
            exception,
        )
        return error_response(
            status_code=500,
            code=50001,
            message="数据库操作失败",
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_exception(
        _request: Request,
        exception: Exception,
    ) -> JSONResponse:
        logger.exception("Unhandled application error", exc_info=exception)
        return error_response(
            status_code=500,
            code=50000,
            message="服务器内部错误",
        )


def error_response(
    status_code: int,
    code: int,
    message: str,
    data: object | None = None,
) -> JSONResponse:
    """Build a JSON error response from the common Result type."""
    result = Result.failure(code=code, message=message, data=data)
    return JSONResponse(
        status_code=status_code,
        content=result.model_dump(mode="json"),
    )


app = create_app()
