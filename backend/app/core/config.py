import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Environment-backed application configuration."""

    app_name: str
    app_env: str
    app_host: str
    app_port: int
    api_prefix: str
    database_host: str
    database_port: int
    database_user: str
    database_name: str
    database_password: str = field(repr=False)
    jwt_secret_key: str = field(repr=False)
    jwt_algorithm: str
    jwt_access_token_expire_minutes: int
    bcrypt_rounds: int
    cpabe_setup_binary: str
    cpabe_keygen_binary: str
    cpabe_encrypt_binary: str
    cpabe_decrypt_binary: str
    cpabe_command_timeout_seconds: int

    @classmethod
    def from_environment(cls) -> "Settings":
        """Read and validate all configuration required by this module."""
        jwt_secret_key = required_env("JWT_SECRET_KEY")
        if len(jwt_secret_key) < 32:
            raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters")

        return cls(
            app_name=optional_env("APP_NAME", "CP-ABE Cloud File Sharing"),
            app_env=optional_env("APP_ENV", "development"),
            app_host=optional_env("APP_HOST", "0.0.0.0"),
            app_port=positive_int_env("APP_PORT", 8000),
            api_prefix=optional_env("API_PREFIX", "/api/v1"),
            database_host=required_env("DB_HOST"),
            database_port=positive_int_env("DB_PORT", 3306),
            database_user=required_env("DB_USER"),
            database_password=required_env("DB_PASSWORD"),
            database_name=required_env("DB_NAME"),
            jwt_secret_key=jwt_secret_key,
            jwt_algorithm=optional_env("JWT_ALGORITHM", "HS256"),
            jwt_access_token_expire_minutes=positive_int_env(
                "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
                60,
            ),
            bcrypt_rounds=positive_int_env("BCRYPT_ROUNDS", 12),
            cpabe_setup_binary=required_env("CPABE_SETUP_BINARY"),
            cpabe_keygen_binary=required_env("CPABE_KEYGEN_BINARY"),
            cpabe_encrypt_binary=required_env("CPABE_ENCRYPT_BINARY"),
            cpabe_decrypt_binary=required_env("CPABE_DECRYPT_BINARY"),
            cpabe_command_timeout_seconds=positive_int_env(
                "CPABE_COMMAND_TIMEOUT_SECONDS",
                30,
            ),
        )

    @property
    def database_url(self) -> URL:
        """Build the SQLAlchemy URL without placing credentials in code."""
        return URL.create(
            drivername="mysql+pymysql",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
            query={"charset": "utf8mb4"},
        )


def required_env(name: str) -> str:
    """Read a required non-empty environment variable."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def optional_env(name: str, default: str) -> str:
    """Read an optional environment variable."""
    return os.getenv(name, default).strip()


def positive_int_env(name: str, default: int) -> int:
    """Read a positive integer environment variable."""
    raw_value = os.getenv(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exception:
        raise RuntimeError(f"{name} must be an integer") from exception
    if value <= 0:
        raise RuntimeError(f"{name} must be greater than zero")
    return value


settings = Settings.from_environment()
