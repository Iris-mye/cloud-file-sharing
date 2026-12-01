import os
import unittest

os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "3306")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-secret-key-with-at-least-32-characters",
)
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.setdefault("CPABE_SETUP_BINARY", "cpabe-setup")
os.environ.setdefault("CPABE_KEYGEN_BINARY", "cpabe-keygen")
os.environ.setdefault("CPABE_ENCRYPT_BINARY", "cpabe-enc")
os.environ.setdefault("CPABE_DECRYPT_BINARY", "cpabe-dec")
os.environ.setdefault("CPABE_COMMAND_TIMEOUT_SECONDS", "30")

from app.core.exceptions import AuthenticationError
from app.core.jwt import JwtService
from app.core.password import PasswordHasher


class PasswordHasherTests(unittest.TestCase):
    def test_hash_does_not_store_plaintext_and_verifies(self) -> None:
        hasher = PasswordHasher(rounds=4)
        password_hash = hasher.hash("ExamplePass123")

        self.assertNotEqual(password_hash, "ExamplePass123")
        self.assertTrue(hasher.verify("ExamplePass123", password_hash))
        self.assertFalse(hasher.verify("WrongPass123", password_hash))


class JwtServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = JwtService(
            secret_key="test-secret-key-with-at-least-32-characters",
            algorithm="HS256",
            expire_minutes=5,
        )

    def test_issued_token_contains_valid_user_claims(self) -> None:
        issued_token = self.service.issue_access_token(7, "USER")
        claims = self.service.decode_access_token(issued_token.access_token)

        self.assertEqual(claims.user_id, 7)
        self.assertEqual(claims.system_role, "USER")

    def test_tampered_token_is_rejected(self) -> None:
        issued_token = self.service.issue_access_token(7, "USER")

        with self.assertRaises(AuthenticationError):
            self.service.decode_access_token(f"{issued_token.access_token}tampered")


if __name__ == "__main__":
    unittest.main()
