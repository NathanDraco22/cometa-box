from pydantic import BaseModel


class DecodedCoreSetting(BaseModel):
    """Content token payload signed by the Service Manager.

    The token has **no** ``exp`` claim: it describes the licensed
    configuration, not the identity of the Service Manager. ``telegramChatId``
    is optional because not every Service Manager version sends it.
    """

    name: str
    nickname: str
    ownerName: str
    isMultiBranch: bool
    isUsingExpirationDate: bool
    isActive: bool
    price: int
    telegramChatId: str | None = None


class BaseCoreSetting(BaseModel):
    nickname: str
    token: str
    servinId: str | None = None


class CreateCoreSetting(BaseCoreSetting):
    pass


class UpdateCoreSetting(BaseModel):
    token: str | None = None


class CoreSettingInDb(BaseCoreSetting):
    id: str
    provisionedAt: int | None = None
    indexVersion: int = 0
    createdAt: int
    updatedAt: int | None = None
