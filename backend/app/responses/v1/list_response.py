from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ListResponse(BaseModel, Generic[T]):  # noqa: UP046 — OKF pattern uses Generic[T]
    count: int
    data: list[T]
