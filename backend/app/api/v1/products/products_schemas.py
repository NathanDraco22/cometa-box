from pydantic import BaseModel


class AdjustStockRequest(BaseModel):
    delta: int


class ProductsByIdsRequest(BaseModel):
    productIds: list[str]
