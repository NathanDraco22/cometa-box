from pydantic import BaseModel


class BaseCounter(BaseModel):
    value: int = 0


class CreateCounter(BaseCounter):
    id: str


class UpdateCounter(BaseModel):
    value: int | None = None


class CounterInDb(BaseCounter):
    id: str
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
