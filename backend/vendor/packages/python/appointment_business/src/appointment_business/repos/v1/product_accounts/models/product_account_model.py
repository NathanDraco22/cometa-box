from pydantic import BaseModel, Field


class BaseProductAccount(BaseModel):
    """Stock, cost and prices of a product in a single branch.

    The pair ``(productId, branchId)`` is the natural key: the collection does
    not store an ``id`` field.
    """

    productId: str
    branchId: str
    # Billing can persist oversold stock as a negative quantity.
    quantity: int = 0
    cost: int = Field(default=0, ge=0)
    price1: int = Field(default=0, ge=0)
    price2: int = Field(default=0, ge=0)
    price3: int = Field(default=0, ge=0)


class CreateProductAccount(BaseProductAccount):
    pass


class UpdateProductAccount(BaseModel):
    quantity: int | None = Field(default=None, ge=0)
    cost: int | None = Field(default=None, ge=0)
    price1: int | None = Field(default=None, ge=0)
    price2: int | None = Field(default=None, ge=0)
    price3: int | None = Field(default=None, ge=0)


class ProductAccountInDb(BaseProductAccount):
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
