from pydantic import BaseModel


class CancelDocumentRequest(BaseModel):
    reason: str | None = None
