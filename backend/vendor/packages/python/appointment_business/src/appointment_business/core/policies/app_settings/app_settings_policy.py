from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from appointment_business.repos.v1.app_settings.models.app_setting_model import (
        AppSettingInDb,
    )


@dataclass(frozen=True)
class AppSettingsPolicy:
    """Decisiones puras derivadas de la configuración del tenant."""

    enable_products_module: bool = False
    enable_billing_module: bool = True
    allow_negative_stock: bool = False
    currency: str = "NIO"
    secondary_currency: str = "USD"
    exchange_rate: float = 0.0
    allow_secondary_currency_payment: bool = False
    show_invoice_total_in_secondary_currency: bool = False
    use_mixed_payments: bool = False
    use_bank_accounts: bool = False
    use_discounts: bool = False
    use_abono_received_amount: bool = False
    round_up_invoice_totals: bool = False
    tax_rate: float = 15.0

    @classmethod
    def from_settings(cls, settings: "AppSettingInDb") -> "AppSettingsPolicy":
        return cls(
            enable_products_module=settings.enableProductsModule,
            enable_billing_module=settings.enableBillingModule,
            allow_negative_stock=settings.allowNegativeStock,
            currency=settings.currency,
            secondary_currency=settings.secondaryCurrency,
            exchange_rate=settings.exchangeRate,
            allow_secondary_currency_payment=(
                settings.allowSecondaryCurrencyPayment
            ),
            show_invoice_total_in_secondary_currency=(
                settings.showInvoiceTotalInSecondaryCurrency
            ),
            use_mixed_payments=settings.useMixedPayments,
            use_bank_accounts=settings.useBankAccounts,
            use_discounts=settings.useDiscounts,
            use_abono_received_amount=settings.useAbonoReceivedAmount,
            round_up_invoice_totals=settings.roundUpInvoiceTotals,
            tax_rate=settings.taxRate,
        )

    @property
    def has_exchange_rate(self) -> bool:
        return self.exchange_rate > 0

    @property
    def secondary_currency_is_distinct(self) -> bool:
        return self.secondary_currency != self.currency

    @property
    def can_charge_in_secondary_currency(self) -> bool:
        return (
            self.allow_secondary_currency_payment
            and self.secondary_currency_is_distinct
            and self.has_exchange_rate
        )

    @property
    def can_show_invoice_total_in_secondary_currency(self) -> bool:
        return (
            self.show_invoice_total_in_secondary_currency
            and self.secondary_currency_is_distinct
            and self.has_exchange_rate
        )

    def can_charge_in(self, currency: str) -> bool:
        if currency == self.currency:
            return True
        if currency == self.secondary_currency:
            return self.can_charge_in_secondary_currency
        return False

    @property
    def products_module_enabled(self) -> bool:
        return self.enable_products_module

    @property
    def billing_module_enabled(self) -> bool:
        return self.enable_billing_module

    @property
    def mixed_payments_enabled(self) -> bool:
        return self.use_mixed_payments

    @property
    def bank_accounts_enabled(self) -> bool:
        return self.use_bank_accounts
