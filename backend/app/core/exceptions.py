class AppException(Exception):
    """Base exception for expected application failures."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: int = 40000,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class ConflictError(AppException):
    """Raised when a unique resource already exists."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409, code=40900)


class AuthenticationError(AppException):
    """Raised when authentication credentials are invalid or expired."""

    def __init__(self, message: str = "登录状态无效或已过期") -> None:
        super().__init__(message, status_code=401, code=40100)


class CpabeToolUnavailableError(AppException):
    """Raised when a required CP-ABE executable cannot be started."""

    def __init__(self) -> None:
        super().__init__(
            "CP-ABE 工具链不可用，请检查部署配置",
            status_code=503,
            code=50301,
        )


class CpabePolicyError(AppException):
    """Raised when cpabe rejects an access-policy expression."""

    def __init__(self) -> None:
        super().__init__(
            "访问策略语法不合法",
            status_code=422,
            code=42201,
        )


class CpabeAccessDeniedError(AppException):
    """Raised when cpabe cannot decrypt with the supplied attributes."""

    def __init__(self) -> None:
        super().__init__(
            "用户属性不满足访问策略或解密失败",
            status_code=403,
            code=40300,
        )


class CpabeCommandError(AppException):
    """Raised when a CP-ABE command fails for an unclassified reason."""

    def __init__(self) -> None:
        super().__init__(
            "CP-ABE 命令执行失败",
            status_code=502,
            code=50201,
        )


class CpabeCommandTimeoutError(AppException):
    """Raised when a CP-ABE command exceeds its configured timeout."""

    def __init__(self) -> None:
        super().__init__(
            "CP-ABE 命令执行超时",
            status_code=504,
            code=50401,
        )
