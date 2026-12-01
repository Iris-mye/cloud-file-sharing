from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.modules.user.models import User
from app.schemas.key_trace_schema import PrivateKeyTraceResponse
from app.service.key_service_client import KeyServiceClient, KeyServiceError


class PrivateKeyTraceError(AppException):
    """Raised when a private-key tracking uid cannot be resolved."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=422, code=42205)


class KeyTraceService:
    """Resolve the tracked user from a serialized CP-ABE private key."""

    def __init__(
        self,
        db: Session,
        key_service_client: KeyServiceClient | None = None,
    ) -> None:
        self._db = db
        self._key_service = key_service_client

    def trace_private_key(self, private_key_text: str) -> PrivateKeyTraceResponse:
        """Extract uid and verify that the tracked user still exists."""
        try:
            user_id = self.key_service.trace_private_key(private_key_text.strip())
        except KeyServiceError as exception:
            raise PrivateKeyTraceError(str(exception)) from exception
        if self._db.get(User, user_id) is None:
            raise PrivateKeyTraceError("追踪UID对应的用户不存在")
        return PrivateKeyTraceResponse(user_id=user_id)

    @property
    def key_service(self) -> KeyServiceClient:
        """Create the configured key-service client on first use."""
        if self._key_service is None:
            self._key_service = KeyServiceClient()
        return self._key_service
