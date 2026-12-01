from typing import Generic, TypeVar

from pydantic import BaseModel

DataT = TypeVar("DataT")


class Result(BaseModel, Generic[DataT]):
    """Uniform response body used by every API."""

    code: int
    message: str
    data: DataT | None = None

    @classmethod
    def success(
        cls,
        data: DataT | None = None,
        message: str = "操作成功",
    ) -> "Result[DataT]":
        """Create a successful response."""
        return cls(code=0, message=message, data=data)

    @classmethod
    def failure(
        cls,
        code: int,
        message: str,
        data: DataT | None = None,
    ) -> "Result[DataT]":
        """Create a failed response."""
        return cls(code=code, message=message, data=data)
