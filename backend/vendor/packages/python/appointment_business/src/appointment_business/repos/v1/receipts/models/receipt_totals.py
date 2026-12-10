from pydantic import BaseModel


class ReceiptTotals(BaseModel):
    count: int = 0
    total: int = 0


class ReceiptPaymentMethodTotal(BaseModel):
    paymentMethod: str
    count: int = 0
    total: int = 0


__all__ = ["ReceiptPaymentMethodTotal", "ReceiptTotals"]
