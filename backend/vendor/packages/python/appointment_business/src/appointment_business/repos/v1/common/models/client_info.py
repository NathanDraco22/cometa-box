from pydantic import BaseModel


class ClientInfo(BaseModel):
    """Snapshot ligero del cliente dentro de una factura o recibo."""

    id: str
    fullName: str
    phone: str
    email: str | None = None
