from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.app_settings.app_settings_controller import (
    app_settings_controller,
)
from appointment_business.repos.v1.app_settings import (
    AppSettingInDb,
    UpdateAppSetting,
)
from appointment_business.repos.v1.users import UserInDb
from main import app
from middleware.depends import get_current_user

TENANT_HEADERS = {"X-Servin": "tenant-test", "X-Branch": "ORIGIN_BRANCH"}


def _user(
    user_id: str,
    full_name: str,
    role: str = "staff",
    access_level: int | None = None,
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=full_name,
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=(
            access_level
            if access_level is not None
            else (100 if role == "admin" else 10)
        ),
        createdAt=1_700_000_000_000,
    )


def _settings() -> AppSettingInDb:
    return AppSettingInDb(
        generalChatId="chat-42",
        enableProductsModule=False,
        enableBillingModule=True,
        allowNegativeStock=False,
        currency="NIO",
        currencySymbol="C$",
        secondaryCurrency="USD",
        secondaryCurrencySymbol="$",
        exchangeRate=36.5,
        showInvoiceTotalInSecondaryCurrency=False,
        allowSecondaryCurrencyPayment=False,
        taxIdLabel="RUC",
        taxName="IVA",
        taxRate=15.0,
        useMixedPayments=True,
        useDiscounts=True,
        useAbonoReceivedAmount=False,
        roundUpInvoiceTotals=True,
        companyLogoUrl=None,
        priceLabels={
            "price1": "Precio 1",
            "price2": "Precio 2",
            "price3": "Precio 3",
        },
        createdAt=1_700_000_000_000,
        updatedAt=1_700_000_000_000,
    )


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb) -> None:
        self.settings = settings
        self.get_calls = 0
        self.update_calls: list[UpdateAppSetting] = []

    async def get_or_create_settings(self) -> AppSettingInDb:
        self.get_calls += 1
        return self.settings

    async def update_settings(self, body: UpdateAppSetting) -> AppSettingInDb:
        self.update_calls.append(body)
        data: dict[str, Any] = self.settings.model_dump()
        payload = body.model_dump(exclude_unset=True)
        price_labels = payload.pop("priceLabels", None)
        data.update(payload)
        if price_labels is not None:
            merged = dict(data["priceLabels"])
            merged.update(
                {
                    key: value
                    for key, value in price_labels.items()
                    if value is not None
                }
            )
            data["priceLabels"] = merged
        data["updatedAt"] = 1_700_000_100_000
        return AppSettingInDb.model_validate(data)


@pytest.fixture(autouse=True)
def _clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("MONGO_URL", raising=False)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> FakeAppSettingsRepository:
    fake = FakeAppSettingsRepository(_settings())
    monkeypatch.setattr(
        app_settings_controller, "app_settings_repo", fake
    )
    return fake


def test_get_app_settings_returns_current_settings(
    client: TestClient, repository: FakeAppSettingsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(
        "/api/v1/app-settings", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    body = response.json()
    assert body["generalChatId"] == "chat-42"
    assert body["enableBillingModule"] is True
    assert body["currency"] == "NIO"
    assert body["priceLabels"]["price2"] == "Precio 2"
    assert repository.get_calls == 1


def test_get_app_settings_requires_authentication(
    client: TestClient, repository: FakeAppSettingsRepository
) -> None:
    response = client.get(
        "/api/v1/app-settings", headers=TENANT_HEADERS
    )

    assert response.status_code == 401
    assert repository.get_calls == 0


def test_patch_app_settings_updates_as_admin(
    client: TestClient, repository: FakeAppSettingsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/app-settings",
        headers=TENANT_HEADERS,
        json={
            "enableProductsModule": True,
            "priceLabels": {"price2": "Mayoreo"},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["enableProductsModule"] is True
    assert body["priceLabels"]["price2"] == "Mayoreo"

    assert len(repository.update_calls) == 1
    recorded = repository.update_calls[0]
    assert recorded.enableProductsModule is True
    assert recorded.priceLabels is not None
    assert recorded.priceLabels.price2 == "Mayoreo"


def test_patch_app_settings_forbidden_for_staff(
    client: TestClient, repository: FakeAppSettingsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff", role="staff", access_level=10
    )

    response = client.patch(
        "/api/v1/app-settings",
        headers=TENANT_HEADERS,
        json={"enableProductsModule": True},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.update_calls == []


def test_patch_app_settings_rejects_invalid_tax_rate(
    client: TestClient, repository: FakeAppSettingsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/app-settings",
        headers=TENANT_HEADERS,
        json={"taxRate": 150},
    )

    assert response.status_code == 422
    assert repository.update_calls == []
