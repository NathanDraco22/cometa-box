from typing import Literal

from pydantic import BaseModel, Field, field_validator

CurrencyCode = Literal["NIO", "USD", "HNL", "GTQ", "CRC", "COP", "MXN", "EUR"]


class PriceLabelsSettings(BaseModel):
    price1: str = "Precio 1"
    price2: str = "Precio 2"
    price3: str = "Precio 3"


class UpdatePriceLabelsSettings(BaseModel):
    price1: str | None = None
    price2: str | None = None
    price3: str | None = None


class BaseAppSetting(BaseModel):
    generalChatId: str = ""
    enableProductsModule: bool = False
    enableBillingModule: bool = True
    allowNegativeStock: bool = False
    currency: CurrencyCode = "NIO"
    currencySymbol: str = Field(default="C$", min_length=1, max_length=8)
    secondaryCurrency: CurrencyCode = "USD"
    secondaryCurrencySymbol: str = Field(default="$", min_length=1, max_length=8)
    exchangeRate: float = Field(default=0.0, ge=0)
    showInvoiceTotalInSecondaryCurrency: bool = False
    allowSecondaryCurrencyPayment: bool = False
    taxIdLabel: str = Field(default="RUC", min_length=1, max_length=32)
    taxName: str = Field(default="IVA", min_length=1, max_length=24)
    taxRate: float = Field(default=15.0, ge=0, le=100)
    useMixedPayments: bool = False
    useBankAccounts: bool = False
    useDiscounts: bool = False
    useAbonoReceivedAmount: bool = False
    useInvoiceCancellations: bool = False
    useReceiptCancellations: bool = False
    roundUpInvoiceTotals: bool = False
    companyLogoUrl: str | None = None
    priceLabels: PriceLabelsSettings = Field(
        default_factory=PriceLabelsSettings
    )

    @field_validator("companyLogoUrl")
    @classmethod
    def _empty_logo_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class CreateAppSetting(BaseAppSetting):
    pass


class UpdateAppSetting(BaseModel):
    generalChatId: str | None = None
    enableProductsModule: bool | None = None
    enableBillingModule: bool | None = None
    allowNegativeStock: bool | None = None
    currency: CurrencyCode | None = None
    currencySymbol: str | None = Field(default=None, min_length=1, max_length=8)
    secondaryCurrency: CurrencyCode | None = None
    secondaryCurrencySymbol: str | None = Field(
        default=None, min_length=1, max_length=8
    )
    exchangeRate: float | None = Field(default=None, ge=0)
    showInvoiceTotalInSecondaryCurrency: bool | None = None
    allowSecondaryCurrencyPayment: bool | None = None
    taxIdLabel: str | None = Field(default=None, min_length=1, max_length=32)
    taxName: str | None = Field(default=None, min_length=1, max_length=24)
    taxRate: float | None = Field(default=None, ge=0, le=100)
    useMixedPayments: bool | None = None
    useBankAccounts: bool | None = None
    useDiscounts: bool | None = None
    useAbonoReceivedAmount: bool | None = None
    useInvoiceCancellations: bool | None = None
    useReceiptCancellations: bool | None = None
    roundUpInvoiceTotals: bool | None = None
    companyLogoUrl: str | None = None
    priceLabels: UpdatePriceLabelsSettings | None = None

    @field_validator("companyLogoUrl")
    @classmethod
    def _empty_logo_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class AppSettingInDb(BaseAppSetting):
    createdAt: int
    updatedAt: int | None = None
