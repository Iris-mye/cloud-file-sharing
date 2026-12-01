from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser
from app.core.database import get_db
from app.core.result import Result
from app.modules.user.schemas import (
    AuthResponse,
    CurrentUserAttributesResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.modules.user.service import UserService
from app.service.user_attribute_service import UserAttributeService

router = APIRouter(prefix="/users", tags=["用户认证"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/register",
    response_model=Result[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
def register_user(
    request: UserRegisterRequest,
    http_request: Request,
    db: DatabaseSession,
) -> Result[UserResponse]:
    user = UserService(db).register(
        request,
        client_ip=http_request.client.host if http_request.client else None,
    )
    return Result.success(UserResponse.model_validate(user), "注册成功")


@router.post(
    "/login",
    response_model=Result[AuthResponse],
    summary="用户登录",
)
def login_user(
    request: UserLoginRequest,
    db: DatabaseSession,
) -> Result[AuthResponse]:
    auth = UserService(db).login(request)
    return Result.success(auth, "登录成功")


@router.get(
    "/me",
    response_model=Result[UserResponse],
    summary="获取当前登录用户",
)
def get_current_user_profile(current_user: CurrentUser) -> Result[UserResponse]:
    return Result.success(UserResponse.model_validate(current_user))


@router.get(
    "/me/attributes",
    response_model=Result[CurrentUserAttributesResponse],
    summary="获取当前用户完整属性及撤销状态",
)
def get_current_user_attributes(
    current_user: CurrentUser,
    db: DatabaseSession,
) -> Result[CurrentUserAttributesResponse]:
    attributes = UserAttributeService(db).get_current_user_attributes(current_user)
    return Result.success(attributes)
