from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

ProductType = Literal["item", "nonInventory", "service"]


class ProductAccount(BaseModel):
    cost: int = Field(default=0, ge=0)
    quantity: int = 0
    price1: int = Field(default=0, ge=0)
    price2: int = Field(default=0, ge=0)
    price3: int = Field(default=0, ge=0)


class UpdateProductAccount(BaseModel):
    cost: int | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, ge=0)
    price1: int | None = Field(default=None, ge=0)
    price2: int | None = Field(default=None, ge=0)
    price3: int | None = Field(default=None, ge=0)


class BaseProduct(BaseModel):
    name: str
    description: str | None = None
    code: str = ""
    altCode: str = ""
    productType: ProductType = "item"
    brandName: str = ""
    unitName: str = "unidad"
    categoryName: str | None = None
    tags: list[str] = Field(default_factory=list)
    hasIva: bool = False
    isActive: bool = True
    durationMinutes: int | None = Field(default=None, ge=0)
    mainImage: str = ""
    extraImages: list[str] = Field(default_factory=list)
    account: ProductAccount = Field(default_factory=ProductAccount)

    @model_validator(mode="after")
    def _normalize_non_inventory_quantity(self) -> "BaseProduct":
        if self.productType != "item":
            self.account.quantity = 0
        return self


class CreateProduct(BaseProduct):
    @model_validator(mode="before")
    @classmethod
    def _reject_negative_initial_quantity(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        account = data.get("account")
        quantity: Any = None
        if isinstance(account, dict):
            quantity = account.get("quantity")
        elif isinstance(account, ProductAccount):
            quantity = account.quantity

        if isinstance(quantity, int) and quantity < 0:
            raise ValueError(
                "La cantidad inicial de un producto no puede ser negativa."
            )
        return data


class UpdateProduct(BaseModel):
    name: str | None = None
    description: str | None = None
    code: str | None = None
    altCode: str | None = None
    productType: ProductType | None = None
    brandName: str | None = None
    unitName: str | None = None
    categoryName: str | None = None
    tags: list[str] | None = None
    hasIva: bool | None = None
    isActive: bool | None = None
    durationMinutes: int | None = Field(default=None, ge=0)
    mainImage: str | None = None
    extraImages: list[str] | None = None
    account: UpdateProductAccount | None = None


class QuantityAttempt(BaseModel):
    """Intento de ajuste atómico de stock: positivo suma, negativo resta."""

    productId: str
    delta: int


class ProductInDb(BaseProduct):
    id: str
    searchPrefixes: list[str] = Field(default_factory=list)
    createdAt: int
    updatedAt: int | None = None
    isDeleted: bool = False
