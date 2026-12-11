from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.policies.app_settings import AppSettingsPolicy
from appointment_business.repos.v1.app_settings.app_settings_repository import (
    AppSettingsRepository,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
    UpdateAppSetting,
    UpdatePriceLabelsSettings,
)


class FakeAppSettingsDataSource:
    """In-memory datasource that applies dotted ``$set`` paths."""

    def __init__(self, stored: dict[str, Any] | None = None) -> None:
        self.stored = deepcopy(stored)
        self.ensured: list[dict[str, Any]] = []
        self.updates: list[dict[str, Any]] = []

    async def get_settings(self) -> dict[str, Any] | None:
        return deepcopy(self.stored)

    async def ensure_settings(
        self, app_setting: dict[str, Any]
    ) -> dict[str, Any] | None:
        self.ensured.append(deepcopy(app_setting))
        if self.stored is None:
            self.stored = deepcopy(app_setting)
        return deepcopy(self.stored)

    async def update_settings(
        self, app_setting: dict[str, Any]
    ) -> dict[str, Any] | None:
        self.updates.append(deepcopy(app_setting))
        if self.stored is None:
            return None

        for path, value in app_setting.items():
            parts = path.split(".")
            target = self.stored

            for part in parts[:-1]:
                child = target.get(part)
                if not isinstance(child, dict):
                    child = {}
                    target[part] = child
                target = child

            target[parts[-1]] = value

        return deepcopy(self.stored)


def _customized_stored() -> dict[str, Any]:
    return {
        "generalChatId": "old-chat",
        "currency": "USD",
        "taxRate": 10.0,
        "priceLabels": {
            "price1": "Uno",
            "price2": "Dos",
            "price3": "Tres",
        },
        "createdAt": 1,
        "updatedAt": 2,
    }


def _repository(stored: dict[str, Any] | None = None) -> tuple[
    AppSettingsRepository, FakeAppSettingsDataSource
]:
    datasource = FakeAppSettingsDataSource(stored)
    return AppSettingsRepository(datasource), datasource  # type: ignore[arg-type]


def test_default_settings_have_phase_two_flags() -> None:
    settings = AppSettingInDb(generalChatId="", createdAt=1)

    assert settings.enableProductsModule is False
    assert settings.enableBillingModule is True
    assert settings.allowNegativeStock is False
    assert settings.currency == "NIO"
    assert settings.currencySymbol == "C$"
    assert settings.secondaryCurrency == "USD"
    assert settings.secondaryCurrencySymbol == "$"
    assert settings.exchangeRate == 0.0
    assert settings.showInvoiceTotalInSecondaryCurrency is False
    assert settings.allowSecondaryCurrencyPayment is False
    assert settings.taxIdLabel == "RUC"
    assert settings.taxName == "IVA"
    assert settings.taxRate == 15.0
    assert settings.useMixedPayments is False
    assert settings.useDiscounts is False
    assert settings.useAbonoReceivedAmount is False
    assert settings.roundUpInvoiceTotals is False
    assert settings.companyLogoUrl is None
    assert settings.priceLabels.price1 == "Precio 1"
    assert settings.priceLabels.price2 == "Precio 2"
    assert settings.priceLabels.price3 == "Precio 3"


def test_update_settings_validation() -> None:
    with pytest.raises(ValidationError):
        UpdateAppSetting(taxRate=100.1)

    with pytest.raises(ValidationError):
        UpdateAppSetting(currency="BRL")  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        UpdateAppSetting(exchangeRate=-0.01)

    with pytest.raises(ValidationError):
        UpdateAppSetting(currencySymbol="")

    assert UpdateAppSetting(companyLogoUrl="   ").companyLogoUrl is None
    assert UpdateAppSetting(companyLogoUrl="").companyLogoUrl is None
    assert (
        UpdateAppSetting(companyLogoUrl="  https://x/logo.png  ").companyLogoUrl
        == "https://x/logo.png"
    )


@pytest.mark.asyncio
async def test_get_or_create_settings_creates_full_default_document() -> None:
    repository, datasource = _repository()

    created = await repository.get_or_create_settings()

    assert datasource.stored is not None
    assert len(datasource.ensured) == 1
    assert created.createdAt > 0
    assert created.updatedAt == created.createdAt
    assert created.generalChatId == ""
    assert created.currency == "NIO"
    assert created.taxRate == 15.0
    assert created.priceLabels.price2 == "Precio 2"
    assert datasource.stored["createdAt"] == created.createdAt
    assert datasource.stored["priceLabels"]["price3"] == "Precio 3"
    # Calling again must not insert a second document.
    again = await repository.get_or_create_settings()
    assert again.createdAt == created.createdAt
    assert len(datasource.ensured) == 1


@pytest.mark.asyncio
async def test_upsert_settings_only_touches_general_chat_id() -> None:
    repository, datasource = _repository(_customized_stored())

    result = await repository.upsert_settings("new-chat")

    assert result.generalChatId == "new-chat"
    assert result.currency == "USD"
    assert result.taxRate == 10.0
    assert result.priceLabels.price1 == "Uno"
    assert result.priceLabels.price2 == "Dos"
    assert result.priceLabels.price3 == "Tres"
    assert result.createdAt == 1

    assert datasource.updates == [
        {"generalChatId": "new-chat", "updatedAt": result.updatedAt}
    ]
    assert datasource.stored is not None
    assert datasource.stored["currency"] == "USD"
    assert datasource.stored["taxRate"] == 10.0
    assert datasource.stored["priceLabels"]["price2"] == "Dos"


@pytest.mark.asyncio
async def test_upsert_settings_with_same_chat_does_not_write() -> None:
    repository, datasource = _repository(_customized_stored())

    result = await repository.upsert_settings("old-chat")

    assert result.generalChatId == "old-chat"
    assert datasource.updates == []
    assert datasource.ensured == []


@pytest.mark.asyncio
async def test_update_settings_partial_price_label_preserves_others() -> None:
    repository, datasource = _repository(_customized_stored())

    result = await repository.update_settings(
        UpdateAppSetting(
            priceLabels=UpdatePriceLabelsSettings(price2="Nuevo Dos")
        )
    )

    assert result.priceLabels.price1 == "Uno"
    assert result.priceLabels.price2 == "Nuevo Dos"
    assert result.priceLabels.price3 == "Tres"
    assert result.currency == "USD"
    assert result.taxRate == 10.0

    assert datasource.stored is not None
    assert datasource.stored["priceLabels"] == {
        "price1": "Uno",
        "price2": "Nuevo Dos",
        "price3": "Tres",
    }
    assert datasource.updates[0].keys() == {
        "priceLabels.price2",
        "updatedAt",
    }


@pytest.mark.asyncio
async def test_update_settings_explicit_logo_none_clears_value() -> None:
    stored = _customized_stored()
    stored["companyLogoUrl"] = "https://old/logo.png"
    repository, datasource = _repository(stored)

    result = await repository.update_settings(
        UpdateAppSetting(companyLogoUrl=None)
    )

    assert result.companyLogoUrl is None
    assert datasource.stored is not None
    assert datasource.stored["companyLogoUrl"] is None


@pytest.mark.asyncio
async def test_update_settings_empty_payload_returns_settings() -> None:
    repository, datasource = _repository(_customized_stored())

    result = await repository.update_settings(UpdateAppSetting())

    assert result.generalChatId == "old-chat"
    assert datasource.updates == []


def test_policy_derives_secondary_currency_decisions() -> None:
    settings = AppSettingInDb(
        generalChatId="",
        createdAt=1,
        enableProductsModule=True,
        allowSecondaryCurrencyPayment=True,
        showInvoiceTotalInSecondaryCurrency=True,
        exchangeRate=36.5,
    )

    policy = AppSettingsPolicy.from_settings(settings)

    assert policy.products_module_enabled is True
    assert policy.billing_module_enabled is True
    assert policy.has_exchange_rate is True
    assert policy.secondary_currency_is_distinct is True
    assert policy.can_charge_in_secondary_currency is True
    assert policy.can_show_invoice_total_in_secondary_currency is True
    assert policy.can_charge_in("NIO") is True
    assert policy.can_charge_in("USD") is True
    assert policy.can_charge_in("EUR") is False


def test_policy_requires_rate_and_distinct_currency() -> None:
    no_rate = AppSettingsPolicy(
        allow_secondary_currency_payment=True, exchange_rate=0.0
    )
    assert no_rate.has_exchange_rate is False
    assert no_rate.can_charge_in_secondary_currency is False
    assert no_rate.can_charge_in("USD") is False

    same_currency = AppSettingsPolicy(
        currency="USD",
        secondary_currency="USD",
        exchange_rate=1.0,
        allow_secondary_currency_payment=True,
        show_invoice_total_in_secondary_currency=True,
    )
    assert same_currency.secondary_currency_is_distinct is False
    assert same_currency.can_charge_in_secondary_currency is False
    assert same_currency.can_show_invoice_total_in_secondary_currency is False
    # Primary currency is always chargeable.
    assert same_currency.can_charge_in("USD") is True

    assert AppSettingsPolicy().can_charge_in("BOB") is False


def test_policy_module_flags() -> None:
    disabled = AppSettingsPolicy()
    assert disabled.products_module_enabled is False
    assert disabled.billing_module_enabled is True
    assert disabled.mixed_payments_enabled is False

    enabled = AppSettingsPolicy(
        enable_products_module=True,
        enable_billing_module=False,
        use_mixed_payments=True,
    )
    assert enabled.products_module_enabled is True
    assert enabled.billing_module_enabled is False
    assert enabled.mixed_payments_enabled is True
