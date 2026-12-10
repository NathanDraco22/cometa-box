from pydantic import BaseModel, Field


class BaseApiKey(BaseModel):
    name: str
    serviceType: str = "custom"
    scopes: list[str] = Field(default_factory=list)
    branchId: str | None = None
    expiresAt: int | None = None


class CreateApiKey(BaseApiKey):
    pass


class UpdateApiKey(BaseModel):
    name: str | None = None
    serviceType: str | None = None
    scopes: list[str] | None = None
    branchId: str | None = None
    expiresAt: int | None = None
    isActive: bool | None = None


class ApiKeyInDb(BaseApiKey):
    id: str
    keyHash: str
    maskedKey: str
    isActive: bool = True
    lastUsedAt: int | None = None
    createdBy: str | None = None
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
