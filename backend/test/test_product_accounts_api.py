import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.product_accounts.product_accounts_controller import (
    product_accounts_controller,
)
from appointment_business.repos.v1.product_accounts import ProductAccountInDb
from appointment_business.repos.v1.users import UserInDb
from main import app
from middleware.depends import get_current_user

TENANT_HEADERS = {"X-Servin": "tenant-test", "X-Branch": "BR-0001"}
TENANT_ONLY_HEADERS = {"X-Servin": "tenant-test"}
PATH = "/api/v1/product-accounts/product/p1"


def _user(
    user_id: str = "0002",
    full_name: str = "Staff",
    *,
    role: str = "staff",
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=full_name,
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=100 if role == "admin" else 10,
        createdAt=1_700_000_000_000,
    )


def _account(
    branch_id: str,
    *,
    product_id: str = "p1",
    quantity: int = 0,
    cost: int = 0,
    price1: int = 0,
) -> ProductAccountInDb:
    return ProductAccountInDb(
        productId=product_id,
        branchId=branch_id,
        quantity=quantity,
        cost=cost,
        price1=price1,
        createdAt=1_700_000_000_000,
    )


class FakeProductAccountsRepository:
    def __init__(self, accounts: list[ProductAccountInDb]) -> None:
        self.accounts = accounts
        self.calls: list[str] = []

    async def get_accounts_by_product(
        self, product_id: str
    ) -> list[ProductAccountInDb]:
        self.calls.append(product_id)
        return [
            account
            for account in self.accounts
            if account.productId == product_id
        ]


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
def repository(
    monkeypatch: pytest.MonkeyPatch,
) -> FakeProductAccountsRepository:
    fake = FakeProductAccountsRepository(
        [
            _account("ORIGIN_BRANCH", quantity=4, cost=100, price1=1000),
            _account("BR-0001", quantity=8, cost=110, price1=1100),
            _account("BR-0002", quantity=0, cost=0, price1=0),
        ]
    )
    monkeypatch.setattr(
        product_accounts_controller, "product_accounts_repo", fake
    )
    return fake


def test_get_product_accounts_requires_authentication(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    response = client.get(PATH, headers=TENANT_HEADERS)

    assert response.status_code == 401
    assert repository.calls == []


def test_get_product_accounts_forbidden_for_staff(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user()

    response = client.get(PATH, headers=TENANT_HEADERS)

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.calls == []


def test_get_product_accounts_returns_all_branches(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(PATH, headers=TENANT_HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert {row["branchId"] for row in body["data"]} == {
        "ORIGIN_BRANCH",
        "BR-0001",
        "BR-0002",
    }
    assert all(row["productId"] == "p1" for row in body["data"])
    assert [row["quantity"] for row in body["data"]] == [4, 8, 0]
    assert repository.calls == ["p1"]


def test_get_product_accounts_serializes_natural_key_without_id(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(PATH, headers=TENANT_HEADERS)

    row = response.json()["data"][0]
    assert "id" not in row
    assert set(row) == {
        "productId",
        "branchId",
        "quantity",
        "cost",
        "price1",
        "price2",
        "price3",
        "createdAt",
        "updatedAt",
        "isDeleted",
    }
    assert row["createdAt"] == 1_700_000_000_000
    assert row["updatedAt"] is None
    assert row["isDeleted"] is False


def test_get_product_accounts_returns_empty_list_for_unknown_product(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(
        "/api/v1/product-accounts/product/unknown",
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {"count": 0, "data": []}


def test_get_product_accounts_serializes_negative_stock(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    repository.accounts[0] = _account(
        "ORIGIN_BRANCH", quantity=-3, cost=100, price1=1000
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(PATH, headers=TENANT_HEADERS)

    assert response.status_code == 200
    assert response.json()["data"][0]["quantity"] == -3


def test_get_product_accounts_does_not_require_branch_header(
    client: TestClient, repository: FakeProductAccountsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.get(PATH, headers=TENANT_ONLY_HEADERS)

    assert response.status_code == 200
    assert response.json()["count"] == 3


def test_products_endpoints_still_require_branch_header(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/products", headers=TENANT_ONLY_HEADERS)

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_REQUIRED"


def test_openapi_contract_for_product_accounts() -> None:
    spec_path = Path(__file__).resolve().parents[1] / "openapi.json"
    spec: dict[str, Any] = json.loads(
        spec_path.read_text(encoding="utf-8")
    )

    paths = spec["paths"]
    operation = paths["/api/v1/product-accounts/product/{product_id}"]["get"]
    response_schema = operation["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    assert response_schema["$ref"] == (
        "#/components/schemas/ListResponse_ProductAccountInDb_"
    )

    schemas = spec["components"]["schemas"]
    account = schemas["ProductAccountInDb"]
    assert "id" not in account["properties"]
    assert set(account["required"]) == {
        "productId",
        "branchId",
        "createdAt",
    }
    for field in ("cost", "price1", "price2", "price3"):
        assert account["properties"][field]["minimum"] == 0

    # Stock is readable even when billing oversold it; only the manual update
    # input keeps the zero floor.
    assert "minimum" not in account["properties"]["quantity"]
    product_account_quantity = schemas["ProductAccount"]["properties"][
        "quantity"
    ]
    assert "minimum" not in product_account_quantity
    update_quantity = schemas["UpdateProductAccount"]["properties"][
        "quantity"
    ]
    assert update_quantity["anyOf"][0]["minimum"] == 0

    # The embedded account shape of ProductInDb did not change.
    product = schemas["ProductInDb"]
    assert product["properties"]["account"] == {
        "$ref": "#/components/schemas/ProductAccount"
    }
    assert "account" not in product["required"]
