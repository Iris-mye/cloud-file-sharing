import os
import subprocess
import unittest
from unittest.mock import patch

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

from app.core.cpabe_cli import CpabeCliService
from app.core.exceptions import (
    CpabeAccessDeniedError,
    CpabeCommandError,
    CpabeCommandTimeoutError,
    CpabePolicyError,
    CpabeToolUnavailableError,
)


class CpabeCliServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = CpabeCliService(
            setup_binary="cpabe-setup",
            keygen_binary="cpabe-keygen",
            encrypt_binary="cpabe-enc",
            decrypt_binary="cpabe-dec",
            timeout_seconds=5,
        )

    @patch("app.core.cpabe_cli.subprocess.run")
    def test_nonzero_return_code_is_checked(self, run_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="unknown command failure",
        )

        with self.assertRaises(CpabeCommandError):
            self.service.setup(["-m", "master_key", "-p", "public_key"])

    @patch("app.core.cpabe_cli.subprocess.run")
    def test_policy_syntax_error_is_classified(self, run_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="parse error in access policy",
        )

        with self.assertRaises(CpabePolicyError):
            self.service.encrypt(["public_key", "message", "policy"])

    @patch("app.core.cpabe_cli.subprocess.run")
    def test_decrypt_failure_is_treated_as_access_denied(self, run_mock) -> None:
        run_mock.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="unable to decrypt",
        )

        with self.assertRaises(CpabeAccessDeniedError):
            self.service.decrypt(["private_key", "ciphertext"])

    @patch("app.core.cpabe_cli.subprocess.run")
    def test_missing_binary_is_reported(self, run_mock) -> None:
        run_mock.side_effect = FileNotFoundError()

        with self.assertRaises(CpabeToolUnavailableError):
            self.service.keygen(["master_key", "private_key", "department"])

    @patch("app.core.cpabe_cli.subprocess.run")
    def test_command_timeout_is_reported(self, run_mock) -> None:
        run_mock.side_effect = subprocess.TimeoutExpired(cmd="cpabe-enc", timeout=5)

        with self.assertRaises(CpabeCommandTimeoutError):
            self.service.encrypt(["public_key", "message", "policy"])


if __name__ == "__main__":
    unittest.main()
