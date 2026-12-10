from pydantic import BaseModel


class UserInfo(BaseModel):
    """Snapshot ligero del usuario dentro de una factura o recibo."""

    id: str
    username: str
    fullName: str
