from pydantic import BaseModel


class CashMovementTotals(BaseModel):
    totalIn: int = 0
    totalOut: int = 0
    netBalance: int = 0
    countIn: int = 0
    countOut: int = 0
    count: int = 0


__all__ = ["CashMovementTotals"]
