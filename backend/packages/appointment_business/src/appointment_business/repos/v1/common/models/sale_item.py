from typing import Literal

from pydantic import BaseModel, Field

from appointment_business.repos.v1.products.models.product_model import (
    ProductType,
)

PaymentType = Literal[
    "cash", "credit", "transfer", "card", "check", "other", "mixed"
]
DiscountType = Literal["percentage", "amount"]
PaymentMethod = Literal["cash", "transfer", "card", "check", "other"]


class ProductItem(BaseModel):
    """Snapshot ligero del producto dentro de una factura."""

    id: str
    name: str
    code: str = ""
    unitName: str = "unidad"
    brandName: str = ""
    categoryName: str | None = None
    tags: list[str] = Field(default_factory=list)
    productType: ProductType = "item"
    mainImage: str = ""
    hasIva: bool = False


class SaleItem(BaseModel):
    """Línea de factura con importes expresados en centavos."""

    product: ProductItem
    selectedPrice: Literal[1, 2, 3] = 1
    quantity: int = Field(gt=0)
    cost: int = Field(ge=0)
    price: int = Field(ge=0)
    subTotal: int = Field(default=0, ge=0)
    discountType: DiscountType | None = None
    discountValue: int = Field(default=0, ge=0)
    totalDiscount: int = Field(default=0, ge=0)
    iva: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)
    invoiceItemIndex: int | None = None
