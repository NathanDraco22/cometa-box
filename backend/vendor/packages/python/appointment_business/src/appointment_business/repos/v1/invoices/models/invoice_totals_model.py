from pydantic import BaseModel


class InvoiceTotals(BaseModel):
    count: int = 0
    total: int = 0
    totalCost: int = 0
    amountPaid: int = 0
    totalRemaining: int = 0


class InvoicePaymentTypeTotal(BaseModel):
    paymentType: str
    count: int = 0
    total: int = 0


class ProductSalesSummary(BaseModel):
    productId: str
    name: str = ""
    quantity: int = 0
    total: int = 0
    totalCost: int = 0


class ProductSalesTotal(ProductSalesSummary):
    pass


__all__ = [
    "InvoicePaymentTypeTotal",
    "InvoiceTotals",
    "ProductSalesSummary",
    "ProductSalesTotal",
]
