from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.core.default_values import ORIGIN_BRANCH_ID

ProductMovementType = Literal["in", "out"]
ProductMovementSubType = Literal[
    "add",
    "remove",
    "invoice",
    "invoice_cancellation",
    "devolution",
    "devolution_cancellation",
]


class BaseProductMovement(BaseModel):
    branchId: str = ORIGIN_BRANCH_ID
    documentId: str | None = None
    productId: str
    productName: str = ""
    type: ProductMovementType
    subType: ProductMovementSubType
    quantity: int = Field(gt=0)


class CreateProductMovement(BaseProductMovement):
    pass


class UpdateProductMovement(BaseModel):
    pass


class ProductMovementInDb(BaseProductMovement):
    id: str
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
