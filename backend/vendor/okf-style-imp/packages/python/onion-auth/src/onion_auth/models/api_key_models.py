from pydantic import BaseModel, Field


class BaseApiKey(BaseModel):
    name: str
    serviceType: str = "custom"
    scopes: list[str] = Field(default_factory=list)
    branchId: str | None = None
    expiresAt: int | None = None


class CreateApiKey(BaseApiKey):
    pass


class ToggleApiKeyRequest(BaseModel):
    isActive: bool


class ApiKeyPublic(BaseApiKey):
    """Representación pública segura (sin keyHash ni rawKey)."""

    id: str
    maskedKey: str
    isActive: bool = True
    createdAt: int
    updatedAt: int | None = None
    lastUsedAt: int | None = None
    createdBy: str | None = None
    isDeleted: bool = False


class ApiKeyInDb(ApiKeyPublic):
    """Modelo de persistencia en BD; almacena únicamente el hash SHA-256."""

    keyHash: str

    def to_public(self) -> ApiKeyPublic:
        return ApiKeyPublic.model_validate(
            self.model_dump(exclude={"keyHash"})
        )


class CreatedApiKeyResponse(ApiKeyPublic):
    """Respuesta única al crear la llave; expone `rawKey` una sola vez."""

    rawKey: str


class ApiKeyListResponse(BaseModel):
    count: int
    data: list[ApiKeyPublic]
