from pydantic import BaseModel


class BankAccountSnapshot(BaseModel):
    """Snapshot inmutable de una cuenta bancaria.

    Se incrusta en documentos transaccionales (facturas, recibos, pagos
    mixtos) para preservar los datos originales aunque la cuenta se renombre
    o se desactive.
    """

    id: str
    bankCode: str
    bankName: str
    accountName: str
    holderName: str
    accountNumber: str = ""


__all__ = ["BankAccountSnapshot"]
