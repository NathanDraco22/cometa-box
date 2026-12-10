from pydantic import BaseModel, Field

from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    CurrencyCode,
)


class PaymentDetail(BaseModel):
    """Detalle de pago en efectivo (moneda primaria o secundaria)."""

    paidCurrency: CurrencyCode
    tenderedAmount: int = Field(ge=0)
    exchangeRate: float = Field(gt=0)
    changeAmount: int = Field(default=0, ge=0)
