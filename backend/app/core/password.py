import bcrypt


class PasswordHasher:
    """Hash and verify passwords with BCrypt."""

    def __init__(self, rounds: int) -> None:
        self._rounds = rounds

    def hash(self, plain_password: str) -> str:
        """Return a BCrypt hash; the plaintext is never stored."""
        password_bytes = encode_password(plain_password)
        hashed_bytes = bcrypt.hashpw(
            password_bytes,
            bcrypt.gensalt(rounds=self._rounds),
        )
        return hashed_bytes.decode("ascii")

    @staticmethod
    def verify(plain_password: str, password_hash: str) -> bool:
        """Check plaintext against a stored BCrypt hash."""
        try:
            return bcrypt.checkpw(
                encode_password(plain_password),
                password_hash.encode("ascii"),
            )
        except (ValueError, UnicodeError):
            return False


def encode_password(plain_password: str) -> bytes:
    """Encode a password and enforce BCrypt's 72-byte limit."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("密码的 UTF-8 编码长度不能超过 72 字节")
    return password_bytes
