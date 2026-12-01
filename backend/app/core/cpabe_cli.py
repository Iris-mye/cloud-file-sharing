import subprocess
from collections.abc import Sequence
from enum import Enum

from app.core.config import settings
from app.core.exceptions import (
    CpabeAccessDeniedError,
    CpabeCommandError,
    CpabeCommandTimeoutError,
    CpabePolicyError,
    CpabeToolUnavailableError,
)

POLICY_ERROR_MARKERS = (
    "syntax error",
    "parse error",
    "unable to parse",
    "invalid policy",
    "policy syntax",
)


class CpabeCommand(str, Enum):
    """CP-ABE toolkit commands used by the application."""

    SETUP = "setup"
    KEYGEN = "keygen"
    ENCRYPT = "encrypt"
    DECRYPT = "decrypt"


class CpabeCliService:
    """Execute the Bethencourt CP-ABE CLI without a shell."""

    def __init__(
        self,
        setup_binary: str,
        keygen_binary: str,
        encrypt_binary: str,
        decrypt_binary: str,
        timeout_seconds: int,
    ) -> None:
        self._binaries = {
            CpabeCommand.SETUP: setup_binary,
            CpabeCommand.KEYGEN: keygen_binary,
            CpabeCommand.ENCRYPT: encrypt_binary,
            CpabeCommand.DECRYPT: decrypt_binary,
        }
        self._timeout_seconds = timeout_seconds

    def setup(self, arguments: Sequence[str]) -> str:
        """Run cpabe-setup."""
        return self._execute(CpabeCommand.SETUP, arguments)

    def keygen(self, arguments: Sequence[str]) -> str:
        """Run cpabe-keygen."""
        return self._execute(CpabeCommand.KEYGEN, arguments)

    def encrypt(self, arguments: Sequence[str]) -> str:
        """Run cpabe-enc and map policy parser failures."""
        return self._execute(CpabeCommand.ENCRYPT, arguments)

    def decrypt(self, arguments: Sequence[str]) -> str:
        """Run cpabe-dec and map attribute-policy failures."""
        return self._execute(CpabeCommand.DECRYPT, arguments)

    def _execute(
        self,
        command: CpabeCommand,
        arguments: Sequence[str],
    ) -> str:
        executable = self._binaries[command]
        try:
            completed = subprocess.run(
                [executable, *arguments],
                capture_output=True,
                check=False,
                shell=False,
                text=True,
                timeout=self._timeout_seconds,
            )
        except subprocess.TimeoutExpired as exception:
            raise CpabeCommandTimeoutError() from exception
        except (FileNotFoundError, PermissionError, OSError) as exception:
            raise CpabeToolUnavailableError() from exception

        if completed.returncode != 0:
            raise_command_error(command, completed)
        return completed.stdout


def raise_command_error(
    command: CpabeCommand,
    completed: subprocess.CompletedProcess[str],
) -> None:
    """Translate a failed CP-ABE command into a domain exception."""
    diagnostic = f"{completed.stdout}\n{completed.stderr}".lower()
    if command == CpabeCommand.ENCRYPT and is_policy_error(diagnostic):
        raise CpabePolicyError()
    if command == CpabeCommand.DECRYPT:
        raise CpabeAccessDeniedError()
    raise CpabeCommandError()


def is_policy_error(diagnostic: str) -> bool:
    """Return whether toolkit output indicates malformed policy syntax."""
    return any(marker in diagnostic for marker in POLICY_ERROR_MARKERS)


cpabe_cli_service = CpabeCliService(
    setup_binary=settings.cpabe_setup_binary,
    keygen_binary=settings.cpabe_keygen_binary,
    encrypt_binary=settings.cpabe_encrypt_binary,
    decrypt_binary=settings.cpabe_decrypt_binary,
    timeout_seconds=settings.cpabe_command_timeout_seconds,
)
