from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.jwt import JwtService, jwt_service
from app.core.password import PasswordHasher
from app.modules.user.crud import UserCRUD
from app.modules.user.models import SystemRole, User
from app.modules.user.schemas import (
    AuthResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.log_schema import OperationType
from app.service.key_service_client import KeyServiceClient
from app.service.log_service import LogService
from app.utils.abe_utils import get_user_effective_attributes


class UserService:
    """Application use cases for user authentication."""

    def __init__(
        self,
        db: Session,
        password_hasher: PasswordHasher | None = None,
        token_service: JwtService | None = None,
        key_service_client: KeyServiceClient | None = None,
    ) -> None:
        self._db = db
        self._users = UserCRUD(db)
        self._passwords = password_hasher or PasswordHasher(settings.bcrypt_rounds)
        self._tokens = token_service or jwt_service
        self._key_service = key_service_client

    def register(
        self,
        request: UserRegisterRequest,
        client_ip: str | None = None,
    ) -> User:
        """Create a normal user and store only a BCrypt password hash."""
        self._ensure_username_available(request.username)
        user = User(
            username=request.username,
            password=self._passwords.hash(request.password),
            department=request.department,
            rank=request.rank,
            role=request.role,
            abe_private_key=None,
            system_role=SystemRole.USER,
        )

        try:
            self._users.create(user)
            user.abe_private_key = self._generate_abe_private_key(
                request,
                user.id,
            )
            user = self._users.commit(user)
        except IntegrityError as exception:
            self._db.rollback()
            raise ConflictError("用户名已存在") from exception
        LogService.record(
            actor=user,
            operation_type=OperationType.KEY_GENERATE,
            target_id=user.id,
            client_ip=client_ip,
            remark="CP-ABE私钥签发",
        )
        return user

    def login(self, request: UserLoginRequest) -> AuthResponse:
        """Verify credentials and issue a JWT access token."""
        user = self._users.get_by_username(request.username)
        if user is None or not self._passwords.verify(request.password, user.password):
            raise AuthenticationError("用户名或密码错误")
        if not user.is_enabled:
            raise AuthenticationError("账号已被管理员禁用，禁止登录")

        issued_token = self._tokens.issue_access_token(
            user_id=user.id,
            system_role=user.system_role.value,
        )
        return AuthResponse(
            access_token=issued_token.access_token,
            expires_in=issued_token.expires_in,
            user=UserResponse.model_validate(user),
        )

    def get_authenticated_user(self, user_id: int) -> User:
        """Load the active user represented by a valid JWT."""
        user = self._users.get_by_id(user_id)
        if user is None or not user.is_enabled:
            raise AuthenticationError()
        return user

    def _ensure_username_available(self, username: str) -> None:
        if self._users.get_by_username(username) is not None:
            raise ConflictError("用户名已存在")

    def _generate_abe_private_key(
        self,
        request: UserRegisterRequest,
        user_id: int,
    ) -> bytes:
        """Generate the user's CP-ABE private key from registration attributes."""
        effective = get_user_effective_attributes(self._db, user_id)
        return self.key_service.keygen(user_id, effective.values)

    @property
    def key_service(self) -> KeyServiceClient:
        """Create the configured key-service client on first use."""
        if self._key_service is None:
            self._key_service = KeyServiceClient()
        return self._key_service
