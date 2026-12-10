from pydantic import BaseModel


class ActivateCoreSettingRequest(BaseModel):
    """Body sent by the Service Manager on activation."""

    nickname: str
    token: str


class UpdateCoreSettingRequest(BaseModel):
    """Body sent by the Service Manager on configuration updates."""

    token: str
