from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationError


@dataclass(frozen=True)
class TokenClaims:
    """Validated claims needed by the application."""

    user_id: int
    system_role: str


@dataclass(frozen=True)
class IssuedToken:
    """Access token and its lifetime in seconds."""

    access_token: str
    expires_in: int


class JwtService:
    """Create and validate JWT access tokens."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        expire_minutes: int,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def issue_access_token(self, user_id: int, system_role: str) -> IssuedToken:
        """Issue a signed access token for one user."""
        issued_at = datetime.now(timezone.utc)
        expires_at = issued_at + timedelta(minutes=self._expire_minutes)
        payload = {
            "sub": str(user_id),
            "system_role": system_role,
            "token_type": "access",
            "iat": issued_at,
            "exp": expires_at,
        }
        encoded_token = jwt.encode(
            payload,
            self._secret_key,
            algorithm=self._algorithm,
        )
        return IssuedToken(
            access_token=encoded_token,
            expires_in=self._expire_minutes * 60,
        )

    def decode_access_token(self, token: str) -> TokenClaims:
        """Validate a token and return its typed application claims."""
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"require_sub": True, "require_exp": True},
            )
            if payload.get("token_type") != "access":
                raise AuthenticationError()
            return TokenClaims(
                user_id=int(payload["sub"]),
                system_role=str(payload["system_role"]),
            )
        except (JWTError, KeyError, TypeError, ValueError) as exception:
            raise AuthenticationError() from exception


jwt_service = JwtService(
    secret_key=settings.jwt_secret_key,
    algorithm=settings.jwt_algorithm,
    expire_minutes=settings.jwt_access_token_expire_minutes,
)
