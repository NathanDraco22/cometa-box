from pydantic import BaseModel, Field


class BaseClient(BaseModel):
    fullName: str
    phone: str
    email: str | None = None
    notes: str | None = None


class CreateClient(BaseClient):
    pass


class UpdateClient(BaseModel):
    fullName: str | None = None
    phone: str | None = None
    email: str | None = None
    notes: str | None = None


class ClientInDb(BaseClient):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
