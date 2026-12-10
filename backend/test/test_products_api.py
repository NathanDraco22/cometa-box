from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.products.products_controller import products_controller
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductInDb,
    UpdateProduct,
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


def _product(product_id: str = "p1", name: str = "Crema") -> ProductInDb:
    return ProductInDb(
        id=product_id,
        name=name,
        productType="item",
        account={
            "cost": 100,
            "quantity": 5,
            "price1": 150,
            "price2": 140,
            "price3": 130,
        },
        createdAt=1_700_000_000_000,
    )


def _product_payload(name: str = "Crema") -> dict[str, Any]:
    return {
        "name": name,
        "productType": "item",
        "account": {"cost": 100, "quantity": 5, "price1": 150},
    }


class FakeProductsRepository:
    def __init__(self, products: list[ProductInDb]) -> None:
        self.products = products
        self.create_calls: list[CreateProduct] = []
        self.get_calls: list[dict[str, Any]] = []
        self.search_calls: list[dict[str, Any]] = []
        self.by_ids_calls: list[list[str]] = []
        self.get_by_id_calls: list[str] = []
        self.update_calls: list[tuple[str, UpdateProduct]] = []
        self.adjust_calls: list[tuple[str, int]] = []
        self.delete_calls: list[str] = []
        self.adjust_error: Exception | None = None

    async def create_product(self, body: CreateProduct) -> ProductInDb:
        self.create_calls.append(body)
        return _product("p-new", body.name)

    async def get_products(
        self,
        offset: int = 0,
        limit: int | None = None,
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
    ) -> list[ProductInDb]:
        self.get_calls.append(
            {
                "offset": offset,
                "limit": limit,
                "product_type": product_type,
                "only_inventory": only_inventory,
                "is_active": is_active,
                "category_name": category_name,
            }
        )
        return self.products

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> list[ProductInDb]:
        self.search_calls.append(
            {
                "text_query": text_query,
                "product_type": product_type,
                "only_inventory": only_inventory,
            }
        )
        return self.products

    async def get_products_by_ids(
        self, product_ids: list[str]
    ) -> list[ProductInDb]:
        self.by_ids_calls.append(product_ids)
        return self.products

    async def get_product_by_id(
        self, product_id: str
    ) -> ProductInDb | None:
        self.get_by_id_calls.append(product_id)
        for product in self.products:
            if product.id == product_id:
                return product
        return None

    async def update_product_by_id(
        self, product_id: str, body: UpdateProduct
    ) -> ProductInDb | None:
        self.update_calls.append((product_id, body))
        for product in self.products:
            if product.id == product_id:
                data = product.model_dump()
                data.update(body.model_dump(exclude_unset=True))
                return ProductInDb.model_validate(data)
        return None

    async def adjust_stock(
        self, product_id: str, delta: int
    ) -> ProductInDb | None:
        self.adjust_calls.append((product_id, delta))
        if self.adjust_error is not None:
            raise self.adjust_error
        product = await self.get_product_by_id(product_id)
        if product is None:
            return None
        data = product.model_dump()
        data["account"]["quantity"] = product.account.quantity + delta
        return ProductInDb.model_validate(data)

    async def delete_product_by_id(
        self, product_id: str
    ) -> ProductInDb | None:
        self.delete_calls.append(product_id)
        for product in self.products:
            if product.id == product_id:
                data = product.model_dump()
                data["isDeleted"] = True
                return ProductInDb.model_validate(data)
        return None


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


async def _create_use_case(body, *, products_repo=None, session_factory=None):
    return await products_repo.create_product(body)


async def _update_use_case(
    product_id, body, *, products_repo=None, session_factory=None
):
    return await products_repo.update_product_by_id(product_id, body)


async def _adjust_use_case(
    product_id, delta, *, products_repo=None, session_factory=None
):
    return await products_repo.adjust_stock(product_id, delta)


@pytest.fixture
def repository(
    monkeypatch: pytest.MonkeyPatch,
) -> FakeProductsRepository:
    fake = FakeProductsRepository([_product("p1"), _product("p2", "Jabón")])
    monkeypatch.setattr(products_controller, "products_repo", fake)
    monkeypatch.setattr(
        products_controller, "create_product_use_case", _create_use_case
    )
    monkeypatch.setattr(
        products_controller, "update_product_use_case", _update_use_case
    )
    monkeypatch.setattr(
        products_controller, "adjust_stock_use_case", _adjust_use_case
    )
    return fake


def test_get_products_passes_filters(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/products",
        params={
            "productType": "item",
            "onlyInventory": "true",
            "isActive": "false",
            "categoryName": "cuidado",
            "limit": 2,
            "offset": 3,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["data"]) == 2
    assert repository.get_calls == [
        {
            "offset": 3,
            "limit": 2,
            "product_type": "item",
            "only_inventory": True,
            "is_active": False,
            "category_name": "cuidado",
        }
    ]


def test_search_products_passes_query_and_filters(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/products/search/crema",
        params={"productType": "item", "onlyInventory": "true"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert repository.search_calls == [
        {
            "text_query": "crema",
            "product_type": "item",
            "only_inventory": True,
        }
    ]


def test_get_products_by_ids(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/products/by-ids",
        json={"productIds": ["p1", "p2"]},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert repository.by_ids_calls == [["p1", "p2"]]


def test_get_product_by_id_returns_product(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/products/p1", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "p1"
    assert response.json()["name"] == "Crema"


def test_get_product_by_id_missing_returns_404(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/products/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "PRODUCT_NOT_FOUND"


def test_create_product_as_admin(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/products",
        json=_product_payload(),
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["id"] == "p-new"
    assert len(repository.create_calls) == 1
    assert repository.create_calls[0].name == "Crema"


def test_create_product_forbidden_for_staff(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff", role="staff", access_level=10
    )

    response = client.post(
        "/api/v1/products",
        json=_product_payload(),
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.create_calls == []


def test_update_product_as_admin(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/products/p1",
        json={"name": "Crema actualizada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Crema actualizada"
    assert len(repository.update_calls) == 1
    assert repository.update_calls[0][0] == "p1"
    assert repository.update_calls[0][1].name == "Crema actualizada"


def test_update_product_missing_returns_404(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/products/unknown",
        json={"name": "Nada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 404
    assert response.json()["code"] == "PRODUCT_NOT_FOUND"


def test_adjust_stock_as_admin(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/products/p1/stock",
        json={"delta": 3},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["account"]["quantity"] == 8
    assert repository.adjust_calls == [("p1", 3)]


def test_adjust_stock_insufficient_returns_400(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    repository.adjust_error = BusinessRuleException(
        "INSUFFICIENT_STOCK", "No hay stock suficiente."
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/products/p1/stock",
        json={"delta": -100},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "INSUFFICIENT_STOCK"


def test_delete_product_as_admin(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.delete(
        "/api/v1/products/p1", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["isDeleted"] is True
    assert repository.delete_calls == ["p1"]


def test_create_product_rejects_negative_quantity(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    payload = _product_payload()
    payload["account"] = {"quantity": -1}

    response = client.post(
        "/api/v1/products", json=payload, headers=TENANT_HEADERS
    )

    assert response.status_code == 422
    assert repository.create_calls == []


def test_create_product_rejects_invalid_product_type(
    client: TestClient, repository: FakeProductsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    payload = _product_payload()
    payload["productType"] = "invalid"

    response = client.post(
        "/api/v1/products", json=payload, headers=TENANT_HEADERS
    )

    assert response.status_code == 422
    assert repository.create_calls == []
