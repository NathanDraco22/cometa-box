"""Tests for per-branch ``ProductAccounts``.

The collection stores one document per ``(productId, branchId)`` and has no
``id`` field. These tests cover the model/collection contract, product CRUD,
stock flows (invoice/devolution), branch backfill and the legacy migration.
"""

from collections.abc import Iterator
from contextlib import asynccontextmanager, contextmanager
from copy import deepcopy
from types import SimpleNamespace
from typing import Any, Self

import pytest
from pydantic import ValidationError

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.devolutions.pipeline.context import (
    CancelDevolutionContext,
    CompleteDevolutionContext,
)
from appointment_business.core.devolutions.pipeline.steps import (
    RestoreReturnedStockStep,
    RevertRestoredStockStep,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.invoices.pipeline.context import (
    CancelInvoiceContext,
    CompleteInvoiceContext,
)
from appointment_business.core.invoices.pipeline.steps.stock_steps import (
    DeductStockStep,
    RestoreStockStep,
)
from appointment_business.core.products import adjust_stock as adjust_stock_use_case
from appointment_business.core.products import create_product as create_product_use_case
from appointment_business.core.products import update_product as update_product_use_case
from appointment_business.core.tenant import reset_tenant, set_tenant
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.branches import (
    BranchesRepository,
    CreateBranch,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.devolutions import DevolutionInDb
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.product_accounts import (
    CreateProductAccount,
    ProductAccountInDb,
    ProductAccountsRepository,
)
from appointment_business.repos.v1.product_accounts import (
    UpdateProductAccount as UpdateProductAccountFields,
)
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementInDb,
)
from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductAccount,
    ProductsRepository,
    QuantityAttempt,
    UpdateProduct,
    UpdateProductAccount,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services.mongo_collections.v1.product_accounts_collection import (
    ProductAccountsCollection,
)

BRANCH_A = "BR-0001"
BRANCH_B = "BR-0002"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@contextmanager
def _tenant_branch(branch_id: str) -> Iterator[None]:
    token = set_tenant("tenant_demo", branch_id=branch_id)
    try:
        yield
    finally:
        reset_tenant(token)


def _account_doc(
    product_id: str,
    branch_id: str,
    *,
    quantity: int = 0,
    cost: int = 0,
    price1: int = 0,
    price2: int = 0,
    price3: int = 0,
    created_at: int = 1,
    updated_at: int | None = None,
    is_deleted: bool = False,
) -> dict[str, Any]:
    return {
        "productId": product_id,
        "branchId": branch_id,
        "quantity": quantity,
        "cost": cost,
        "price1": price1,
        "price2": price2,
        "price3": price3,
        "createdAt": created_at,
        "updatedAt": updated_at,
        "isDeleted": is_deleted,
    }


def _product_doc(
    product_id: str = "P1",
    *,
    name: str | None = None,
    product_type: str = "item",
    is_deleted: bool = False,
    account: dict[str, Any] | None = None,
) -> dict[str, Any]:
    document: dict[str, Any] = {
        "id": product_id,
        "name": name or f"Producto {product_id}",
        "description": None,
        "code": product_id,
        "altCode": "",
        "productType": product_type,
        "brandName": "",
        "unitName": "unidad",
        "categoryName": None,
        "tags": [],
        "hasIva": False,
        "isActive": True,
        "durationMinutes": None,
        "mainImage": "",
        "extraImages": [],
        "searchPrefixes": [],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": is_deleted,
    }
    if account is not None:
        document["account"] = deepcopy(account)
    return document


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "enableProductsModule": True,
        "enableBillingModule": True,
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _user(user_id: str = "U1") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        createdAt=1_700_000_000_000,
    )


def _client_info() -> ClientInfo:
    return ClientInfo(id="C1", fullName="Ana Pérez", phone="88888888")


def _product_item(
    product_id: str = "P1", product_type: str = "item"
) -> ProductItem:
    return ProductItem(
        id=product_id,
        name=f"Producto {product_id}",
        code=product_id,
        productType=product_type,  # type: ignore[arg-type]
    )


def _sale_item(
    quantity: int = 1,
    *,
    product_id: str = "P1",
    product_type: str = "item",
) -> SaleItem:
    return SaleItem(
        product=_product_item(product_id, product_type),
        quantity=quantity,
        cost=200,
        price=1000,
    )


def _invoice(
    branch_id: str = ORIGIN_BRANCH_ID,
    *,
    status: str = "completed",
    items: list[SaleItem] | None = None,
) -> InvoiceInDb:
    sale_items = items or []
    return InvoiceInDb(
        id="I1",
        docNumber="FAC-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        saleItems=sale_items,
        status=status,  # type: ignore[arg-type]
        total=sum(item.quantity * item.price for item in sale_items),
        createdAt=1,
    )


def _devolution(
    branch_id: str = ORIGIN_BRANCH_ID,
    *,
    status: str = "completed",
    items: list[SaleItem] | None = None,
) -> DevolutionInDb:
    returned = items or []
    return DevolutionInDb(
        id="D1",
        docNumber="DEV-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        originalInvoiceId="I1",
        originalInvoiceDocNumber="FAC-000001",
        returnedItems=returned,
        status=status,  # type: ignore[arg-type]
        total=sum(item.quantity * item.price for item in returned),
        totalCost=sum(item.quantity * item.cost for item in returned),
        createdAt=1,
    )


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class FakeProductsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []
        self.paginate_calls: list[dict[str, Any]] = []
        self.search_calls: list[dict[str, Any]] = []
        self.search_results: list[dict[str, Any]] = []
        self.by_ids_calls: list[list[str]] = []
        self.get_by_id_calls: list[str] = []
        self.updates: list[dict[str, Any]] = []
        self.deleted: list[str] = []
        self.legacy_calls: list[dict[str, Any]] = []
        self.unset_calls: list[dict[str, Any]] = []

    async def create_product(
        self, product: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(product))
        self.documents[product["id"]] = deepcopy(product)
        return product

    def _alive_documents(self) -> list[dict[str, Any]]:
        items = [
            deepcopy(document)
            for document in self.documents.values()
            if not document.get("isDeleted")
        ]
        items.sort(key=lambda document: document["id"])
        return items

    async def get_products(
        self,
        offset: int = 0,
        limit: int | None = None,
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
    ) -> list[dict[str, Any]]:
        self.paginate_calls.append(
            {
                "offset": offset,
                "limit": limit,
                "product_type": product_type,
                "only_inventory": only_inventory,
                "is_active": is_active,
                "category_name": category_name,
            }
        )
        items = self._alive_documents()
        end = None if limit is None else offset + limit
        return items[offset:end]

    async def get_product_by_id(
        self, product_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        self.get_by_id_calls.append(product_id)
        document = self.documents.get(product_id)
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def get_products_by_ids(
        self, product_ids: list[str]
    ) -> list[dict[str, Any]]:
        self.by_ids_calls.append(list(product_ids))
        return [
            deepcopy(self.documents[product_id])
            for product_id in product_ids
            if product_id in self.documents
            and not self.documents[product_id].get("isDeleted")
        ]

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> list[dict[str, Any]]:
        self.search_calls.append(
            {
                "text_query": text_query,
                "product_type": product_type,
                "only_inventory": only_inventory,
            }
        )
        return deepcopy(self.search_results)

    async def update_product_by_id(
        self,
        product_id: str,
        product: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(product_id)
        if document is None or document.get("isDeleted"):
            return None
        self.updates.append(deepcopy(product))
        document.update(deepcopy(product))
        return deepcopy(document)

    async def delete_product_by_id(
        self, product_id: str
    ) -> dict[str, Any] | None:
        document = self.documents.get(product_id)
        if document is None or document.get("isDeleted"):
            return None
        self.deleted.append(product_id)
        document["isDeleted"] = True
        document["updatedAt"] = 2
        return deepcopy(document)

    async def get_legacy_account_products(
        self, limit: int, offset: int = 0
    ) -> list[dict[str, Any]]:
        self.legacy_calls.append({"limit": limit, "offset": offset})
        items = [
            deepcopy(document)
            for document in self.documents.values()
            if "account" in document and not document.get("isDeleted")
        ]
        items.sort(key=lambda document: document["id"])
        return items[offset : offset + limit]

    async def unset_account_field(
        self, product_ids: list[str], session: Any = None
    ) -> None:
        self.unset_calls.append(
            {"product_ids": list(product_ids), "session": session}
        )
        for product_id in product_ids:
            document = self.documents.get(product_id)
            if document is not None:
                document.pop("account", None)


class FakeProductAccountsDataSource:
    def __init__(self) -> None:
        self.documents: dict[tuple[str, str], dict[str, Any]] = {}
        self.create_many_calls: list[dict[str, Any]] = []
        self.bulk_upsert_calls: list[dict[str, Any]] = []
        self.upsert_calls: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.single_calls: list[dict[str, Any]] = []
        self.by_product_calls: list[str] = []
        self.quantity_attempts_calls: list[dict[str, Any]] = []
        self.increment_calls: list[dict[str, Any]] = []
        self.reset_calls: list[dict[str, Any]] = []
        self.fail_create: Exception | None = None
        self.fail_upsert: Exception | None = None
        self.before_increment: Any = None

    def seed(
        self,
        product_id: str,
        branch_id: str,
        *,
        quantity: int = 0,
        cost: int = 0,
        price1: int = 0,
        price2: int = 0,
        price3: int = 0,
        created_at: int = 1,
        is_deleted: bool = False,
    ) -> None:
        self.documents[(product_id, branch_id)] = _account_doc(
            product_id,
            branch_id,
            quantity=quantity,
            cost=cost,
            price1=price1,
            price2=price2,
            price3=price3,
            created_at=created_at,
            is_deleted=is_deleted,
        )

    def _visible(self, product_id: str, branch_id: str) -> dict[str, Any] | None:
        document = self.documents.get((product_id, branch_id))
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def create_many_product_accounts(
        self, product_accounts: list[dict[str, Any]], session: Any = None
    ) -> None:
        if self.fail_create is not None:
            raise self.fail_create
        self.create_many_calls.append(
            {"accounts": deepcopy(product_accounts), "session": session}
        )
        for account in product_accounts:
            key = (account["productId"], account["branchId"])
            self.documents[key] = deepcopy(account)

    async def bulk_upsert_product_accounts(
        self, product_accounts: list[dict[str, Any]], session: Any = None
    ) -> int:
        self.bulk_upsert_calls.append(
            {"accounts": deepcopy(product_accounts), "session": session}
        )
        inserted = 0
        for account in product_accounts:
            key = (account["productId"], account["branchId"])
            if key not in self.documents:
                self.documents[key] = deepcopy(account)
                inserted += 1
        return inserted

    async def get_product_account(
        self, product_id: str, branch_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        self.single_calls.append(
            {
                "product_id": product_id,
                "branch_id": branch_id,
                "session": session,
            }
        )
        return self._visible(product_id, branch_id)

    async def get_product_accounts_by_product_ids(
        self,
        product_ids: list[str],
        branch_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        self.list_calls.append(
            {
                "product_ids": list(product_ids),
                "branch_id": branch_id,
                "session": session,
            }
        )
        return [
            document
            for product_id in product_ids
            if (document := self._visible(product_id, branch_id)) is not None
        ]

    async def get_product_accounts_by_product(
        self, product_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        self.by_product_calls.append(product_id)
        return [
            deepcopy(document)
            for (stored_product_id, _), document in self.documents.items()
            if stored_product_id == product_id
            and not document.get("isDeleted")
        ]

    async def upsert_product_account(
        self,
        product_id: str,
        branch_id: str,
        values: dict[str, Any],
        updated_at: int,
        created_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any]:
        if self.fail_upsert is not None:
            raise self.fail_upsert
        key = (product_id, branch_id)
        document = self.documents.get(key)
        if document is None:
            document = _account_doc(
                product_id,
                branch_id,
                created_at=created_at or updated_at,
            )
        document.update(deepcopy(values))
        document["updatedAt"] = updated_at
        document["isDeleted"] = False
        self.documents[key] = document
        self.upsert_calls.append(
            {
                "product_id": product_id,
                "branch_id": branch_id,
                "values": deepcopy(values),
                "updated_at": updated_at,
                "created_at": created_at,
                "session": session,
            }
        )
        return deepcopy(document)

    async def apply_quantity_attempts(
        self,
        attempts: list[dict[str, Any]],
        branch_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        self.quantity_attempts_calls.append(
            {
                "attempts": deepcopy(attempts),
                "branch_id": branch_id,
                "updated_at": updated_at,
                "session": session,
            }
        )
        for attempt in attempts:
            key = (attempt["productId"], branch_id)
            document = self.documents.get(key)
            if document is None:
                document = _account_doc(
                    attempt["productId"],
                    branch_id,
                    created_at=updated_at,
                )
                self.documents[key] = document
            # Mirrors the MongoDB ``$inc``: no lower bound is enforced.
            document["quantity"] += attempt["delta"]
            document["updatedAt"] = updated_at

    async def increment_quantity(
        self,
        product_id: str,
        branch_id: str,
        delta: int,
        updated_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        self.increment_calls.append(
            {
                "product_id": product_id,
                "branch_id": branch_id,
                "delta": delta,
                "updated_at": updated_at,
                "session": session,
            }
        )
        key = (product_id, branch_id)
        document = self.documents.get(key)
        if self.before_increment is not None:
            self.before_increment(product_id, branch_id, delta)
            document = self.documents.get(key)
        if delta < 0:
            if document is None:
                return None
            if document["quantity"] < -delta:
                return None
        if document is None:
            document = _account_doc(
                product_id,
                branch_id,
                created_at=updated_at,
            )
            self.documents[key] = document
        document["quantity"] += delta
        document["updatedAt"] = updated_at
        document["isDeleted"] = False
        return deepcopy(document)

    async def reset_quantity_for_product(
        self, product_id: str, updated_at: int, session: Any = None
    ) -> None:
        self.reset_calls.append(
            {
                "product_id": product_id,
                "updated_at": updated_at,
                "session": session,
            }
        )
        for (stored_product_id, _), document in self.documents.items():
            if stored_product_id == product_id:
                document["quantity"] = 0
                document["updatedAt"] = updated_at


class FakeBranchesRepository:
    def __init__(self, branch_ids: list[str] | None = None) -> None:
        self.branch_ids = branch_ids or [ORIGIN_BRANCH_ID]

    async def get_branch_by_id(self, branch_id: str) -> Any:
        if branch_id in self.branch_ids:
            return SimpleNamespace(id=branch_id)
        return None

    async def get_all_branches(
        self, is_active: bool | None = None
    ) -> list[Any]:
        return [SimpleNamespace(id=branch_id) for branch_id in self.branch_ids]


class FakeProductMovementsRepository:
    def __init__(self) -> None:
        self.created: list[CreateProductMovement] = []
        self.batches: list[list[CreateProductMovement]] = []
        self.sessions: list[Any] = []
        self.fail_create: Exception | None = None

    async def create_product_movement(
        self,
        create: CreateProductMovement,
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> ProductMovementInDb:
        if self.fail_create is not None:
            raise self.fail_create
        self.created.append(create)
        self.sessions.append(session)
        return ProductMovementInDb(
            id=f"PM-{len(self.created)}",
            createdAt=created_at or 1,
            **create.model_dump(),
        )

    async def create_movements_batch(
        self,
        creates: list[CreateProductMovement],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[ProductMovementInDb]:
        self.batches.append(list(creates))
        items = []
        for create in creates:
            self.created.append(create)
            self.sessions.append(session)
            items.append(
                ProductMovementInDb(
                    id=f"PM-{len(self.created)}",
                    createdAt=created_at or 1,
                    **create.model_dump(),
                )
            )
        return items


class FakeAppSettingsRepository:
    def __init__(self, enable_products_module: bool = False) -> None:
        self.settings = AppSettingInDb(
            createdAt=1,
            enableProductsModule=enable_products_module,
        )

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings

    async def get_settings(self) -> AppSettingInDb:
        return self.settings


def _repository(
    datasource: FakeProductsDataSource | None = None,
    *,
    enable_products_module: bool = False,
    product_movements_repo: FakeProductMovementsRepository | None = None,
    branch_ids: list[str] | None = None,
    accounts_ds: FakeProductAccountsDataSource | None = None,
) -> tuple[
    ProductsRepository,
    FakeProductsDataSource,
    FakeProductAccountsDataSource,
]:
    products_ds = datasource or FakeProductsDataSource()
    movements_repo = product_movements_repo or FakeProductMovementsRepository()
    branches = branch_ids or [ORIGIN_BRANCH_ID]
    accounts = accounts_ds or FakeProductAccountsDataSource()
    repository = ProductsRepository(
        products_ds,  # type: ignore[arg-type]
        FakeAppSettingsRepository(enable_products_module),  # type: ignore[arg-type]
        movements_repo,  # type: ignore[arg-type]
        FakeBranchesRepository(branches),  # type: ignore[arg-type]
        ProductAccountsRepository(accounts),  # type: ignore[arg-type]
    )
    return repository, products_ds, accounts


# ---------------------------------------------------------------------------
# Model and collection
# ---------------------------------------------------------------------------


def test_product_account_in_db_uses_natural_key_and_ms_timestamps() -> None:
    account = ProductAccountInDb(
        productId="P1",
        branchId=BRANCH_A,
        quantity=3,
        cost=100,
        price1=150,
        price2=160,
        price3=170,
        createdAt=1_700_000_000_000,
    )

    data = account.model_dump()

    assert "id" not in data
    assert set(data) == {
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
    assert data["createdAt"] == 1_700_000_000_000
    assert data["updatedAt"] is None
    assert data["isDeleted"] is False
    assert account.productId == "P1"
    assert account.branchId == BRANCH_A


def test_product_account_quantity_allows_negative_but_manual_update_does_not() -> (
    None
):
    created = CreateProductAccount(productId="P1", branchId=BRANCH_A)

    assert created.quantity == 0
    assert created.cost == 0
    assert created.price1 == 0
    assert created.price2 == 0
    assert created.price3 == 0

    # Billing can persist negative stock; reads must accept it.
    in_db = ProductAccountInDb(
        productId="P1",
        branchId=BRANCH_A,
        quantity=-3,
        createdAt=1,
    )
    assert in_db.quantity == -3

    for field in ("cost", "price1", "price2", "price3"):
        with pytest.raises(ValidationError):
            ProductAccountInDb(
                productId="P1",
                branchId=BRANCH_A,
                createdAt=1,
                **{field: -1},
            )

    # The manual PATCH input never writes negative quantities.
    with pytest.raises(ValidationError):
        UpdateProductAccountFields(quantity=-1)

    # Initial creation still rejects negative quantities, even for non-item
    # products whose persisted quantity is normalized to zero.
    with pytest.raises(ValidationError):
        CreateProduct(
            name="Crema",
            productType="item",
            account=ProductAccount(quantity=-1),
        )
    with pytest.raises(ValidationError):
        CreateProduct(
            name="Corte",
            productType="service",
            account=ProductAccount(quantity=-1),
        )


@pytest.mark.asyncio
async def test_product_accounts_collection_declares_expected_indexes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeIndexCollection:
        def __init__(self) -> None:
            self.indexes: list[Any] = []

        async def create_indexes(self, indexes: list[Any]) -> None:
            self.indexes.extend(indexes)

    fake_mongo = FakeIndexCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    await collection.create_indexes()

    by_name = {
        index.document["name"]: index.document
        for index in fake_mongo.indexes
    }
    unique = by_name["ux_product_accounts_product_branch"]
    lookup = by_name["ix_product_accounts_branch_product"]

    assert list(unique["key"].items()) == [
        ("productId", 1),
        ("branchId", 1),
    ]
    assert unique.get("unique") is True
    assert list(lookup["key"].items()) == [
        ("branchId", 1),
        ("productId", 1),
    ]
    assert lookup.get("unique") is not True


@pytest.mark.asyncio
async def test_product_accounts_collection_create_many_uses_one_insert_many(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeInsertCollection:
        def __init__(self) -> None:
            self.insert_many_calls: list[tuple[list[dict[str, Any]], Any]] = []

        async def insert_many(
            self, documents: list[dict[str, Any]], session: Any = None
        ) -> None:
            self.insert_many_calls.append((deepcopy(documents), session))

    fake_mongo = FakeInsertCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    documents = [
        _account_doc("P1", ORIGIN_BRANCH_ID),
        _account_doc("P1", BRANCH_A),
        _account_doc("P1", BRANCH_B),
    ]
    await collection.create_many_product_accounts(documents, session="S1")
    await collection.create_many_product_accounts([], session="S2")

    assert len(fake_mongo.insert_many_calls) == 1
    stored, session = fake_mongo.insert_many_calls[0]
    assert stored == documents
    assert session == "S1"


@pytest.mark.asyncio
async def test_product_accounts_collection_increment_uses_atomic_floor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeCollection:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []

        async def find_one_and_update(
            self,
            filter_query: dict[str, Any],
            update: dict[str, Any],
            *,
            upsert: bool,
            return_document: Any,
            session: Any = None,
        ) -> dict[str, Any] | None:
            self.calls.append(
                {
                    "filter": filter_query,
                    "update": update,
                    "upsert": upsert,
                    "session": session,
                }
            )
            return {
                "productId": "P1",
                "branchId": BRANCH_A,
                "quantity": 2,
                "createdAt": 1,
                "updatedAt": 10,
                "isDeleted": False,
            }

    fake_mongo = FakeCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    await collection.increment_quantity("P1", BRANCH_A, -3, 10, session="S1")
    await collection.increment_quantity("P1", BRANCH_A, 4, 11)

    decrement, increment = fake_mongo.calls
    assert decrement["filter"] == {
        "productId": "P1",
        "branchId": BRANCH_A,
        "quantity": {"$gte": 3},
    }
    assert decrement["update"]["$inc"] == {"quantity": -3}
    assert decrement["upsert"] is False
    assert decrement["session"] == "S1"

    assert increment["filter"] == {
        "productId": "P1",
        "branchId": BRANCH_A,
    }
    assert increment["update"]["$inc"] == {"quantity": 4}
    assert increment["upsert"] is True


@pytest.mark.asyncio
async def test_product_accounts_collection_ensure_many_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeBulkCollection:
        def __init__(self) -> None:
            self.rows: dict[tuple[str, str], dict[str, Any]] = {}
            self.bulk_calls: list[tuple[list[Any], Any]] = []

        async def bulk_write(
            self, operations: list[Any], session: Any = None
        ) -> Any:
            self.bulk_calls.append((list(operations), session))
            inserted = 0
            for operation in operations:
                key = (
                    operation._filter["productId"],
                    operation._filter["branchId"],
                )
                if key not in self.rows:
                    self.rows[key] = {
                        **operation._filter,
                        **deepcopy(
                            operation._doc.get("$setOnInsert", {})
                        ),
                    }
                    inserted += 1
                else:
                    for field, value in operation._doc.get("$set", {}).items():
                        self.rows[key][field] = value
            return SimpleNamespace(upserted_count=inserted)

    fake_mongo = FakeBulkCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    first = [_account_doc("P1", BRANCH_A, quantity=5, cost=100)]
    second = [_account_doc("P1", BRANCH_A, quantity=99, cost=999)]

    assert await collection.bulk_upsert_product_accounts(first, session="S1") == 1
    assert await collection.bulk_upsert_product_accounts(second, session="S2") == 0

    assert fake_mongo.rows[("P1", BRANCH_A)]["quantity"] == 5
    assert fake_mongo.rows[("P1", BRANCH_A)]["cost"] == 100
    assert len(fake_mongo.bulk_calls) == 2
    operations, _ = fake_mongo.bulk_calls[1]
    assert len(operations) == 1
    assert "$setOnInsert" in operations[0]._doc
    assert "$set" not in operations[0]._doc


@pytest.mark.asyncio
async def test_product_accounts_collection_upsert_keeps_created_at(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeFindOneAndUpdateCollection:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []

        async def find_one_and_update(
            self,
            query: dict[str, Any],
            update: dict[str, Any],
            upsert: bool = False,
            return_document: Any = None,
            session: Any = None,
        ) -> dict[str, Any]:
            self.calls.append(
                {
                    "query": deepcopy(query),
                    "update": deepcopy(update),
                    "upsert": upsert,
                    "session": session,
                }
            )
            return {
                **query,
                **update["$setOnInsert"],
                **update["$set"],
            }

    fake_mongo = FakeFindOneAndUpdateCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    await collection.upsert_product_account(
        "P1",
        BRANCH_A,
        {"quantity": 3},
        updated_at=500,
        created_at=100,
        session="S1",
    )

    call = fake_mongo.calls[0]
    assert call["query"] == {"productId": "P1", "branchId": BRANCH_A}
    assert call["update"]["$set"] == {
        "quantity": 3,
        "updatedAt": 500,
        "isDeleted": False,
    }
    assert call["update"]["$setOnInsert"] == {"createdAt": 100}
    assert call["upsert"] is True
    assert call["session"] == "S1"


@pytest.mark.asyncio
async def test_product_accounts_collection_list_query_uses_in_and_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeCursor:
        def __init__(self, documents: list[dict[str, Any]]) -> None:
            self.documents = documents

        async def to_list(
            self, length: int | None = None
        ) -> list[dict[str, Any]]:
            return deepcopy(self.documents)

        async def close(self) -> None:
            return None

    class FakeFindCollection:
        def __init__(self) -> None:
            self.queries: list[dict[str, Any]] = []

        def find(
            self, query: dict[str, Any], session: Any = None
        ) -> FakeCursor:
            self.queries.append(deepcopy(query))
            return FakeCursor(
                [
                    _account_doc("P1", BRANCH_A),
                    _account_doc("P2", BRANCH_A),
                ]
            )

    fake_mongo = FakeFindCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    result = await collection.fetch_product_accounts_by_product_ids(
        ["P1", "P2"], BRANCH_A, session="S1"
    )

    assert [document["productId"] for document in result] == ["P1", "P2"]
    assert fake_mongo.queries == [
        {
            "productId": {"$in": ["P1", "P2"]},
            "branchId": BRANCH_A,
            "isDeleted": {"$ne": True},
        }
    ]


@pytest.mark.asyncio
async def test_upsert_account_creates_then_updates_existing() -> None:
    accounts_ds = FakeProductAccountsDataSource()
    repository = ProductAccountsRepository(accounts_ds)  # type: ignore[arg-type]

    created = await repository.upsert_account(
        "P1",
        BRANCH_A,
        UpdateProductAccountFields(quantity=2, price1=1500),
    )

    assert created.productId == "P1"
    assert created.branchId == BRANCH_A
    assert created.quantity == 2
    assert created.price1 == 1500
    assert created.createdAt > 0
    created_at = created.createdAt

    updated = await repository.upsert_account(
        "P1",
        BRANCH_A,
        UpdateProductAccountFields(quantity=7),
    )

    assert updated.quantity == 7
    assert updated.price1 == 1500
    assert updated.createdAt == created_at
    assert updated.updatedAt is not None
    assert len(accounts_ds.upsert_calls) == 2
    # ``exclude_unset`` prevents clearing sibling fields with ``None``.
    assert accounts_ds.upsert_calls[1]["values"] == {"quantity": 7}


@pytest.mark.asyncio
async def test_soft_deleted_account_is_ignored_and_revived() -> None:
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed(
        "P1", BRANCH_A, quantity=5, price1=1000, is_deleted=True
    )
    repository = ProductAccountsRepository(accounts_ds)  # type: ignore[arg-type]

    assert await repository.get_account("P1", BRANCH_A) is None

    revived = await repository.upsert_account(
        "P1",
        BRANCH_A,
        UpdateProductAccountFields(quantity=2),
    )

    assert revived.isDeleted is False
    assert revived.quantity == 2
    assert revived.price1 == 1000


@pytest.mark.asyncio
async def test_reset_quantities_for_product_only_touches_that_product(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=4, price1=1000)
    accounts_ds.seed("P1", BRANCH_A, quantity=8, price1=1100)
    accounts_ds.seed("P2", ORIGIN_BRANCH_ID, quantity=3, price1=2000)
    repository = ProductAccountsRepository(accounts_ds)  # type: ignore[arg-type]

    await repository.reset_quantities_for_product(
        "P1", updated_at=999, session="S1"
    )

    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 0
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 0
    assert accounts_ds.documents[("P2", ORIGIN_BRANCH_ID)]["quantity"] == 3
    assert accounts_ds.documents[("P1", BRANCH_A)]["price1"] == 1100
    assert accounts_ds.reset_calls == [
        {"product_id": "P1", "updated_at": 999, "session": "S1"}
    ]

    class FakeUpdateManyCollection:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []

        async def update_many(
            self,
            query: dict[str, Any],
            update: dict[str, Any],
            session: Any = None,
        ) -> None:
            self.calls.append(
                {
                    "query": deepcopy(query),
                    "update": deepcopy(update),
                    "session": session,
                }
            )

    fake_mongo = FakeUpdateManyCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )
    await collection.reset_quantity_for_product(
        "P1", updated_at=999, session="S2"
    )

    assert fake_mongo.calls == [
        {
            "query": {"productId": "P1", "isDeleted": {"$ne": True}},
            "update": {"$set": {"quantity": 0, "updatedAt": 999}},
            "session": "S2",
        }
    ]


# ---------------------------------------------------------------------------
# Product creation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_product_creates_one_account_per_branch() -> None:
    repository, products_ds, accounts_ds = _repository(
        enable_products_module=True,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A, BRANCH_B],
    )

    with _tenant_branch(BRANCH_A):
        product = await repository.create_product(
            CreateProduct(
                name="Crema",
                productType="item",
                account=ProductAccount(
                    quantity=5,
                    cost=100,
                    price1=1500,
                    price2=1400,
                    price3=1300,
                ),
            )
        )

    assert product.account.quantity == 5
    assert product.account.price1 == 1500
    assert len(accounts_ds.create_many_calls) == 1
    created_accounts = accounts_ds.create_many_calls[0]["accounts"]
    assert len(created_accounts) == 3

    by_branch = {account["branchId"]: account for account in created_accounts}
    assert set(by_branch) == {ORIGIN_BRANCH_ID, BRANCH_A, BRANCH_B}

    active = by_branch[BRANCH_A]
    assert active["quantity"] == 5
    assert active["cost"] == 100
    assert active["price1"] == 1500
    assert active["price2"] == 1400
    assert active["price3"] == 1300

    for branch_id in (ORIGIN_BRANCH_ID, BRANCH_B):
        account = by_branch[branch_id]
        assert account["quantity"] == 0
        assert account["cost"] == 0
        assert account["price1"] == 0
        assert account["price2"] == 0
        assert account["price3"] == 0

    persisted = products_ds.created[0]
    assert "account" not in persisted
    assert persisted["productType"] == "item"


@pytest.mark.asyncio
@pytest.mark.parametrize("product_type", ["service", "nonInventory"])
async def test_create_non_item_zeroes_quantity_in_every_branch(
    product_type: str,
) -> None:
    repository, _, accounts_ds = _repository(
        enable_products_module=False,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch(BRANCH_A):
        product = await repository.create_product(
            CreateProduct(
                name="Corte",
                productType=product_type,  # type: ignore[arg-type]
                account=ProductAccount(
                    quantity=9,
                    cost=50,
                    price1=800,
                ),
            )
        )

    assert product.account.quantity == 0
    created_accounts = accounts_ds.create_many_calls[0]["accounts"]
    assert all(account["quantity"] == 0 for account in created_accounts)

    active = next(
        account
        for account in created_accounts
        if account["branchId"] == BRANCH_A
    )
    assert active["cost"] == 50
    assert active["price1"] == 800


@pytest.mark.asyncio
async def test_create_product_rejects_unknown_active_branch() -> None:
    repository, products_ds, accounts_ds = _repository(
        enable_products_module=True,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch("BR-9999"), pytest.raises(
        NotFoundException
    ) as error:
        await repository.create_product(
            CreateProduct(
                name="Crema",
                productType="item",
                account=ProductAccount(quantity=1),
            )
        )

    assert error.value.code == "BRANCH_NOT_FOUND"
    assert products_ds.created == []
    assert accounts_ds.create_many_calls == []


@pytest.mark.asyncio
async def test_create_product_use_case_rolls_back_when_accounts_insert_fails() -> (
    None
):
    repository, products_ds, accounts_ds = _repository(
        enable_products_module=True,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )
    accounts_ds.fail_create = RuntimeError("insert_many failed")

    class RollbackTransaction:
        async def __aenter__(self) -> Self:
            self.products_snapshot = deepcopy(products_ds.documents)
            self.created_snapshot = deepcopy(products_ds.created)
            return self

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            *_: object,
        ) -> None:
            if exc_type is None:
                return
            products_ds.documents = self.products_snapshot
            products_ds.created = self.created_snapshot

    class FakeSession:
        async def start_transaction(self) -> RollbackTransaction:
            return RollbackTransaction()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield FakeSession()

    with _tenant_branch(BRANCH_A), pytest.raises(RuntimeError):
        await create_product_use_case(
            CreateProduct(
                name="Crema",
                productType="item",
                account=ProductAccount(quantity=5),
            ),
            products_repo=repository,
            session_factory=session_factory,
        )

    # The transaction wraps product + accounts: no orphan product remains.
    assert products_ds.created == []
    assert products_ds.documents == {}
    assert accounts_ds.documents == {}


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------


def _read_fixture() -> tuple[
    ProductsRepository,
    FakeProductsDataSource,
    FakeProductAccountsDataSource,
]:
    products_ds = FakeProductsDataSource(
        [_product_doc("P1"), _product_doc("P2")]
    )
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=9, price1=1000)
    accounts_ds.seed("P1", BRANCH_A, quantity=4, price1=1400)
    accounts_ds.seed("P2", ORIGIN_BRANCH_ID, quantity=1, price1=2000)
    accounts_ds.seed("P2", BRANCH_A, quantity=6, price1=2200)
    repository, _, _ = _repository(
        products_ds,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )
    return repository, products_ds, accounts_ds


@pytest.mark.asyncio
async def test_get_products_resolves_active_branch_with_a_single_bulk_query() -> (
    None
):
    repository, _, accounts_ds = _read_fixture()

    with _tenant_branch(BRANCH_A):
        products = await repository.get_products()

    assert {product.id: product.account.quantity for product in products} == {
        "P1": 4,
        "P2": 6,
    }
    assert {product.id: product.account.price1 for product in products} == {
        "P1": 1400,
        "P2": 2200,
    }
    assert len(accounts_ds.list_calls) == 1
    assert accounts_ds.list_calls[0]["product_ids"] == ["P1", "P2"]
    assert accounts_ds.list_calls[0]["branch_id"] == BRANCH_A
    assert accounts_ds.single_calls == []


@pytest.mark.asyncio
async def test_search_and_by_ids_resolve_active_branch_without_n_plus_one() -> (
    None
):
    repository, products_ds, accounts_ds = _read_fixture()
    products_ds.search_results = [_product_doc("P1")]

    with _tenant_branch(BRANCH_A):
        found = await repository.search_products("crema")
        by_ids = await repository.get_products_by_ids(["P2", "P1"])

    assert [product.id for product in found] == ["P1"]
    assert found[0].account.quantity == 4
    assert [product.id for product in by_ids] == ["P2", "P1"]
    assert {product.id: product.account.quantity for product in by_ids} == {
        "P2": 6,
        "P1": 4,
    }
    # One bulk query per list call: no per-product query.
    assert len(accounts_ds.list_calls) == 2
    assert accounts_ds.list_calls[0]["product_ids"] == ["P1"]
    assert accounts_ds.list_calls[1]["product_ids"] == ["P2", "P1"]
    assert all(
        call["branch_id"] == BRANCH_A for call in accounts_ds.list_calls
    )
    assert accounts_ds.single_calls == []


@pytest.mark.asyncio
async def test_get_product_by_id_resolves_active_branch() -> None:
    repository, _, accounts_ds = _read_fixture()

    with _tenant_branch(BRANCH_A):
        product = await repository.get_product_by_id("P1")

    assert product is not None
    assert product.account.quantity == 4
    assert product.account.price1 == 1400
    assert accounts_ds.single_calls == [
        {"product_id": "P1", "branch_id": BRANCH_A, "session": None}
    ]
    assert accounts_ds.list_calls == []


@pytest.mark.asyncio
async def test_missing_account_returns_zero_account_without_breaking() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P3")])
    accounts_ds = FakeProductAccountsDataSource()
    repository, _, _ = _repository(
        products_ds,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch(BRANCH_A):
        product = await repository.get_product_by_id("P3")
        listed = await repository.get_products()

    assert product is not None
    assert product.account == ProductAccount()
    assert listed[0].account == ProductAccount()


@pytest.mark.asyncio
async def test_legacy_product_without_embedded_account_validates() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    assert "account" not in products_ds.documents["P1"]
    repository, _, _ = _repository(products_ds)

    product = await repository.get_product_by_id("P1")

    assert product is not None
    assert product.account == ProductAccount()


@pytest.mark.asyncio
async def test_legacy_embedded_account_is_ignored_until_migration() -> None:
    legacy_account = {
        "quantity": 12,
        "cost": 100,
        "price1": 1500,
        "price2": 0,
        "price3": 0,
    }
    products_ds = FakeProductsDataSource(
        [_product_doc("P1", account=legacy_account)]
    )
    repository, _, _ = _repository(products_ds)

    product = await repository.get_product_by_id("P1")

    # Only ProductAccounts is read: the migration must run before deploying.
    assert product is not None
    assert product.account == ProductAccount()
    assert product.account.quantity == 0


# ---------------------------------------------------------------------------
# Product PATCH
# ---------------------------------------------------------------------------


def _update_fixture(
    *,
    product_type: str = "item",
    enable_products_module: bool = True,
) -> tuple[
    ProductsRepository,
    FakeProductsDataSource,
    FakeProductAccountsDataSource,
]:
    products_ds = FakeProductsDataSource(
        [_product_doc("P1", product_type=product_type)]
    )
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed(
        "P1",
        ORIGIN_BRANCH_ID,
        quantity=4,
        cost=100,
        price1=1000,
        price2=2000,
        price3=3000,
    )
    accounts_ds.seed(
        "P1",
        BRANCH_A,
        quantity=8,
        cost=110,
        price1=1100,
        price2=2100,
        price3=3100,
    )
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=enable_products_module,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )
    return repository, products_ds, accounts_ds


@pytest.mark.asyncio
async def test_update_account_only_changes_active_branch() -> None:
    repository, _, accounts_ds = _update_fixture()

    with _tenant_branch(BRANCH_A):
        updated = await repository.update_product_by_id(
            "P1",
            UpdateProduct(account=UpdateProductAccount(price1=1500)),
        )

    assert updated is not None
    assert updated.account.price1 == 1500
    assert updated.account.quantity == 8

    active = accounts_ds.documents[("P1", BRANCH_A)]
    other = accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]
    assert active["price1"] == 1500
    assert active["quantity"] == 8
    assert other["price1"] == 1000
    assert other["quantity"] == 4
    assert len(accounts_ds.upsert_calls) == 1
    assert accounts_ds.upsert_calls[0]["branch_id"] == BRANCH_A


@pytest.mark.asyncio
async def test_update_global_fields_does_not_touch_any_account() -> None:
    repository, _, accounts_ds = _update_fixture()
    before = deepcopy(accounts_ds.documents)

    updated = await repository.update_product_by_id(
        "P1", UpdateProduct(name="Crema renovada")
    )

    assert updated is not None
    assert updated.name == "Crema renovada"
    assert accounts_ds.upsert_calls == []
    assert accounts_ds.reset_calls == []
    assert accounts_ds.documents == before


@pytest.mark.asyncio
@pytest.mark.parametrize("target_type", ["service", "nonInventory"])
async def test_item_to_non_item_resets_quantity_in_all_branches(
    target_type: str,
) -> None:
    repository, _, accounts_ds = _update_fixture()

    with _tenant_branch(BRANCH_A):
        updated = await repository.update_product_by_id(
            "P1", UpdateProduct(productType=target_type)  # type: ignore[arg-type]
        )

    assert updated is not None
    assert updated.productType == target_type
    assert updated.account.quantity == 0
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 0
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 0
    # Cost and prices are preserved; only quantity is zeroed.
    assert accounts_ds.documents[("P1", BRANCH_A)]["price1"] == 1100
    assert len(accounts_ds.reset_calls) == 1


@pytest.mark.asyncio
async def test_non_item_to_item_requires_products_module() -> None:
    repository, products_ds, _ = _update_fixture(
        product_type="service",
        enable_products_module=False,
    )

    with _tenant_branch(BRANCH_A), pytest.raises(
        BusinessRuleException
    ) as error:
        await repository.update_product_by_id(
            "P1", UpdateProduct(productType="item")
        )

    assert error.value.code == "PRODUCTS_MODULE_DISABLED"
    assert products_ds.documents["P1"]["productType"] == "service"


@pytest.mark.asyncio
async def test_non_item_to_item_updates_only_the_active_branch() -> None:
    repository, products_ds, accounts_ds = _update_fixture(
        product_type="service",
        enable_products_module=True,
    )
    # A service never keeps stock.
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=0)
    accounts_ds.seed("P1", BRANCH_A, quantity=0)

    with _tenant_branch(BRANCH_A):
        updated = await repository.update_product_by_id(
            "P1",
            UpdateProduct(
                productType="item",
                account=UpdateProductAccount(quantity=7),
            ),
        )

    assert updated is not None
    assert updated.productType == "item"
    assert updated.account.quantity == 7
    assert products_ds.documents["P1"]["productType"] == "item"
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 7
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 0


# ---------------------------------------------------------------------------
# Stock adjustments
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_adjust_stock_only_changes_active_branch_and_movement() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1", name="Crema")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=10)
    accounts_ds.seed("P1", BRANCH_A, quantity=4)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch(BRANCH_A):
        added = await repository.adjust_stock("P1", 3)
        removed = await repository.adjust_stock("P1", -2)

    assert added is not None
    assert added.account.quantity == 7
    assert removed is not None
    assert removed.account.quantity == 5
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 10
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 5
    assert len(movements_repo.created) == 2
    assert all(
        movement.branchId == BRANCH_A for movement in movements_repo.created
    )
    assert movements_repo.created[0].type == "in"
    assert movements_repo.created[0].subType == "add"
    assert movements_repo.created[0].quantity == 3
    assert movements_repo.created[1].type == "out"
    assert movements_repo.created[1].subType == "remove"
    assert movements_repo.created[1].quantity == 2


@pytest.mark.asyncio
async def test_adjust_stock_uses_active_branch_stock_for_insufficient() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=100)
    accounts_ds.seed("P1", BRANCH_A, quantity=2)
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch(BRANCH_A), pytest.raises(
        BusinessRuleException
    ) as error:
        await repository.adjust_stock("P1", -3)

    assert error.value.code == "INSUFFICIENT_STOCK"
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 2
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 100


@pytest.mark.asyncio
async def test_adjust_stock_creates_missing_account_and_movement() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", ORIGIN_BRANCH_ID, quantity=10)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )

    with _tenant_branch(BRANCH_A):
        adjusted = await repository.adjust_stock("P1", 5)

    assert adjusted is not None
    assert adjusted.account.quantity == 5
    created = accounts_ds.documents[("P1", BRANCH_A)]
    assert created["quantity"] == 5
    assert created["cost"] == 0
    assert len(movements_repo.created) == 1
    assert movements_repo.created[0].branchId == BRANCH_A
    assert movements_repo.created[0].documentId is None
    assert movements_repo.created[0].quantity == 5


@pytest.mark.asyncio
async def test_adjust_stock_rejects_a_concurrent_sale_between_read_and_inc() -> (
    None
):
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=1)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A],
    )

    def _concurrent_sale(product_id: str, branch_id: str, delta: int) -> None:
        # The policy already read quantity=1. A sale lands before the atomic
        # increment, leaving zero in the account.
        if delta < 0 and (product_id, branch_id) == ("P1", BRANCH_A):
            accounts_ds.documents[("P1", BRANCH_A)]["quantity"] = 0

    accounts_ds.before_increment = _concurrent_sale

    with _tenant_branch(BRANCH_A), pytest.raises(
        BusinessRuleException
    ) as error:
        await repository.adjust_stock("P1", -1)

    assert error.value.code == "INSUFFICIENT_STOCK"
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 0
    assert movements_repo.created == []


@pytest.mark.asyncio
async def test_adjust_stock_use_case_reuses_session_for_movement() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=5)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A],
    )

    class FakeTransaction:
        async def __aenter__(self) -> None:
            return None

        async def __aexit__(self, *_: object) -> None:
            return None

    class FakeSession:
        async def start_transaction(self) -> FakeTransaction:
            return FakeTransaction()

    session = FakeSession()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield session

    with _tenant_branch(BRANCH_A):
        adjusted = await adjust_stock_use_case(
            "P1",
            1,
            products_repo=repository,
            session_factory=session_factory,
        )

    assert adjusted is not None
    assert adjusted.account.quantity == 6
    assert accounts_ds.increment_calls[0]["session"] is session
    assert movements_repo.sessions == [session]


@pytest.mark.asyncio
async def test_update_product_use_case_uses_transaction_for_account_change() -> (
    None
):
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=5, price1=1000)
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A],
    )

    class FakeTransaction:
        async def __aenter__(self) -> None:
            return None

        async def __aexit__(self, *_: object) -> None:
            return None

    class FakeSession:
        async def start_transaction(self) -> FakeTransaction:
            return FakeTransaction()

    session = FakeSession()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield session

    with _tenant_branch(BRANCH_A):
        updated = await update_product_use_case(
            "P1",
            UpdateProduct(account=UpdateProductAccount(price1=1500)),
            products_repo=repository,
            session_factory=session_factory,
        )

    assert updated is not None
    assert updated.account.price1 == 1500
    assert accounts_ds.upsert_calls[0]["session"] is session


@pytest.mark.asyncio
async def test_update_product_use_case_rolls_back_product_and_account() -> None:
    products_ds = FakeProductsDataSource(
        [_product_doc("P1", name="Original")]
    )
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=5, price1=1000)
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A],
    )
    accounts_ds.fail_upsert = RuntimeError("account upsert failed")
    products_before = deepcopy(products_ds.documents)
    accounts_before = deepcopy(accounts_ds.documents)

    class RollbackTransaction:
        async def __aenter__(self) -> None:
            self.products = deepcopy(products_ds.documents)
            self.accounts = deepcopy(accounts_ds.documents)

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            *_: object,
        ) -> None:
            if exc_type is None:
                return
            products_ds.documents = self.products
            accounts_ds.documents = self.accounts

    class FakeSession:
        async def start_transaction(self) -> RollbackTransaction:
            return RollbackTransaction()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield FakeSession()

    with _tenant_branch(BRANCH_A), pytest.raises(RuntimeError):
        await update_product_use_case(
            "P1",
            UpdateProduct(
                name="Cambiado",
                account=UpdateProductAccount(price1=2000),
            ),
            products_repo=repository,
            session_factory=session_factory,
        )

    # The product name and the branch account are restored together.
    assert products_ds.documents == products_before
    assert accounts_ds.documents == accounts_before
    assert products_ds.documents["P1"]["name"] == "Original"
    assert accounts_ds.documents[("P1", BRANCH_A)]["price1"] == 1000


@pytest.mark.asyncio
async def test_adjust_stock_use_case_rolls_back_account_and_movement() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=5)
    movements_repo = FakeProductMovementsRepository()
    movements_repo.fail_create = RuntimeError("movement failed")
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A],
    )
    accounts_before = deepcopy(accounts_ds.documents)

    class RollbackTransaction:
        async def __aenter__(self) -> None:
            self.accounts = deepcopy(accounts_ds.documents)
            self.movements = list(movements_repo.created)

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            *_: object,
        ) -> None:
            if exc_type is None:
                return
            accounts_ds.documents = self.accounts
            movements_repo.created = self.movements

    class FakeSession:
        async def start_transaction(self) -> RollbackTransaction:
            return RollbackTransaction()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield FakeSession()

    with _tenant_branch(BRANCH_A), pytest.raises(RuntimeError):
        await adjust_stock_use_case(
            "P1",
            -2,
            products_repo=repository,
            session_factory=session_factory,
        )

    assert accounts_ds.documents == accounts_before
    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 5
    assert movements_repo.created == []


@pytest.mark.asyncio
async def test_invoice_completion_deducts_only_invoice_branch() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=10)
    accounts_ds.seed("P1", BRANCH_B, quantity=10)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A, BRANCH_B],
    )
    invoice = _invoice(
        branch_id=BRANCH_A, items=[_sale_item(quantity=3)]
    )
    context = CompleteInvoiceContext(
        invoice_id=invoice.id,
        completed_by=_user(),
        invoice=invoice,
        settings=_settings(),
        normalized_items=invoice.saleItems,
    )

    await DeductStockStep(repository, movements_repo).execute(context)

    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 7
    assert accounts_ds.documents[("P1", BRANCH_B)]["quantity"] == 10
    assert len(movements_repo.created) == 1
    movement = movements_repo.created[0]
    assert movement.branchId == BRANCH_A
    assert movement.documentId == "FAC-000001"
    assert movement.type == "out"
    assert movement.subType == "invoice"
    assert movement.quantity == 3


@pytest.mark.asyncio
async def test_invoice_cancellation_restores_only_invoice_branch() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=7)
    accounts_ds.seed("P1", BRANCH_B, quantity=10)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A, BRANCH_B],
    )
    invoice = _invoice(
        branch_id=BRANCH_A, items=[_sale_item(quantity=3)]
    )
    context = CancelInvoiceContext(
        invoice_id=invoice.id,
        cancelled_by=_user(),
        invoice=invoice,
    )
    step = RestoreStockStep(repository, movements_repo)
    assert step.should_execute(context) is True

    await step.execute(context)

    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 10
    assert accounts_ds.documents[("P1", BRANCH_B)]["quantity"] == 10
    movement = movements_repo.created[0]
    assert movement.branchId == BRANCH_A
    assert movement.documentId == "FAC-000001"
    assert movement.type == "in"
    assert movement.subType == "invoice_cancellation"


@pytest.mark.asyncio
async def test_devolution_completion_restores_only_devolution_branch() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=5)
    accounts_ds.seed("P1", BRANCH_B, quantity=9)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A, BRANCH_B],
    )
    devolution = _devolution(
        branch_id=BRANCH_A, items=[_sale_item(quantity=2)]
    )
    context = CompleteDevolutionContext(
        devolution_id=devolution.id,
        completed_by=_user(),
        devolution=devolution,
    )

    await RestoreReturnedStockStep(
        repository, movements_repo
    ).execute(context)

    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 7
    assert accounts_ds.documents[("P1", BRANCH_B)]["quantity"] == 9
    movement = movements_repo.created[0]
    assert movement.branchId == BRANCH_A
    assert movement.type == "in"
    assert movement.subType == "devolution"
    assert movement.quantity == 2


@pytest.mark.asyncio
async def test_devolution_cancellation_reverts_only_devolution_branch() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=7)
    accounts_ds.seed("P1", BRANCH_B, quantity=9)
    movements_repo = FakeProductMovementsRepository()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A, BRANCH_B],
    )
    devolution = _devolution(
        branch_id=BRANCH_A, items=[_sale_item(quantity=2)]
    )
    context = CancelDevolutionContext(
        devolution_id=devolution.id,
        cancelled_by=_user(),
        devolution=devolution,
    )
    step = RevertRestoredStockStep(repository, movements_repo)
    assert step.should_execute(context) is True

    await step.execute(context)

    assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == 5
    assert accounts_ds.documents[("P1", BRANCH_B)]["quantity"] == 9
    movement = movements_repo.created[0]
    assert movement.branchId == BRANCH_A
    assert movement.type == "out"
    assert movement.subType == "devolution_cancellation"


@pytest.mark.asyncio
async def test_oversold_invoice_leaves_negative_quantity_readable() -> None:
    products_ds = FakeProductsDataSource([_product_doc("P1")])
    accounts_ds = FakeProductAccountsDataSource()
    accounts_ds.seed("P1", BRANCH_A, quantity=1)
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[BRANCH_A, BRANCH_B],
    )

    with _tenant_branch(BRANCH_A):
        await repository.apply_quantity_attempts(
            [QuantityAttempt(productId="P1", delta=-3)],
            BRANCH_A,
            updated_at=100,
        )
        # Billing may oversell; the negative quantity is a valid persisted
        # state and must remain readable.
        assert accounts_ds.documents[("P1", BRANCH_A)]["quantity"] == -2

        product = await repository.get_product_by_id("P1")
        assert product is not None
        assert product.account.quantity == -2


# ---------------------------------------------------------------------------
# Branch creation / backfill
# ---------------------------------------------------------------------------


class FakeCountersRepository:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.keys: list[str] = []

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        self.keys.append(counter_name)
        self.values[counter_name] = self.values.get(counter_name, 0) + 1
        return SimpleNamespace(value=self.values[counter_name])


class FakeBranchesDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }

    async def create_branch(
        self, branch: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.documents[branch["id"]] = deepcopy(branch)
        return deepcopy(branch)

    async def get_branch_by_id(
        self, branch_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(branch_id)
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)


class FakeBranchProductsRepository:
    def __init__(self, error: Exception | None = None) -> None:
        self.backfilled: list[tuple[str, int]] = []
        self.error = error

    async def backfill_branch_accounts(
        self, branch_id: str, batch_size: int = 500
    ) -> int:
        self.backfilled.append((branch_id, batch_size))
        if self.error is not None:
            raise self.error
        return 0


def _branch_doc(branch_id: str, name: str = "Origen") -> dict[str, Any]:
    return {
        "id": branch_id,
        "name": name,
        "idCard": "",
        "address": "",
        "email": "",
        "phone": "",
        "description": "",
        "imageUrl": None,
        "isActive": True,
        "searchPrefixes": [],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": False,
    }


@pytest.mark.asyncio
async def test_backfill_branch_accounts_is_batched_and_idempotent() -> None:
    products_ds = FakeProductsDataSource(
        [
            _product_doc("P1"),
            _product_doc("P2"),
            _product_doc("P3"),
            _product_doc("P4", is_deleted=True),
        ]
    )
    accounts_ds = FakeProductAccountsDataSource()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID],
    )

    created = await repository.backfill_branch_accounts(
        "BR-NEW", batch_size=2
    )

    assert created == 3
    assert [call["limit"] for call in products_ds.paginate_calls] == [2, 2]
    assert [len(call["accounts"]) for call in accounts_ds.bulk_upsert_calls] == [
        2,
        1,
    ]
    assert {
        product_id
        for product_id, branch_id in accounts_ds.documents
        if branch_id == "BR-NEW"
    } == {"P1", "P2", "P3"}
    assert all(
        document["quantity"] == 0
        for (_, branch_id), document in accounts_ds.documents.items()
        if branch_id == "BR-NEW"
    )
    assert ("P4", "BR-NEW") not in accounts_ds.documents

    # Idempotent: a second run neither duplicates nor overwrites quantity and
    # reports zero actual inserts.
    accounts_ds.documents[("P1", "BR-NEW")]["quantity"] = 5
    created_again = await repository.backfill_branch_accounts(
        "BR-NEW", batch_size=3
    )

    assert created_again == 0
    assert accounts_ds.documents[("P1", "BR-NEW")]["quantity"] == 5
    assert len(accounts_ds.documents) == 3


@pytest.mark.asyncio
async def test_create_branch_triggers_backfill() -> None:
    branches_ds = FakeBranchesDataSource(
        [_branch_doc(ORIGIN_BRANCH_ID)]
    )
    counters = FakeCountersRepository()
    products_repo = FakeBranchProductsRepository()
    repository = BranchesRepository(  # type: ignore[arg-type]
        branches_ds=branches_ds,  # type: ignore[arg-type]
        counters_repo=counters,  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
    )

    branch = await repository.create_branch(CreateBranch(name="Norte"))

    assert branch.id == "BR-0001"
    assert products_repo.backfilled == [("BR-0001", 500)]
    assert "BR-0001" in branches_ds.documents


@pytest.mark.asyncio
async def test_create_branch_returns_branch_when_backfill_fails(
    caplog: pytest.LogCaptureFixture,
) -> None:
    branches_ds = FakeBranchesDataSource(
        [_branch_doc(ORIGIN_BRANCH_ID)]
    )
    products_repo = FakeBranchProductsRepository(
        error=RuntimeError("backfill failed")
    )
    repository = BranchesRepository(  # type: ignore[arg-type]
        branches_ds=branches_ds,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
    )

    with caplog.at_level("ERROR"):
        branch = await repository.create_branch(CreateBranch(name="Norte"))

    # The branch is returned even when the best-effort backfill fails.
    assert branch.id == "BR-0001"
    assert branch.name == "Norte"
    assert products_repo.backfilled == [("BR-0001", 500)]
    assert "backfill failed" in caplog.text
    created = [
        document
        for document in branches_ds.documents.values()
        if document["name"] == "Norte"
    ]
    assert len(created) == 1
    assert created[0]["id"] == "BR-0001"


# ---------------------------------------------------------------------------
# Legacy migration
# ---------------------------------------------------------------------------


def _migration_fixture(
    products: list[dict[str, Any]],
) -> tuple[
    ProductsRepository,
    FakeProductsDataSource,
    FakeProductAccountsDataSource,
]:
    products_ds = FakeProductsDataSource(products)
    accounts_ds = FakeProductAccountsDataSource()
    repository, _, _ = _repository(
        products_ds,
        enable_products_module=True,
        accounts_ds=accounts_ds,
        branch_ids=[ORIGIN_BRANCH_ID, BRANCH_A],
    )
    return repository, products_ds, accounts_ds


@pytest.mark.asyncio
async def test_migration_dry_run_does_not_write() -> None:
    repository, products_ds, accounts_ds = _migration_fixture(
        [
            _product_doc(
                "P1",
                account={
                    "quantity": 5,
                    "cost": 100,
                    "price1": 1500,
                    "price2": 0,
                    "price3": 0,
                },
            ),
            _product_doc(
                "P2",
                account={
                    "quantity": 2,
                    "cost": 50,
                    "price1": 900,
                    "price2": 0,
                    "price3": 0,
                },
            ),
        ]
    )

    counts = await repository.migrate_legacy_product_accounts(dry_run=True)

    assert counts == {
        "products": 2,
        "accounts": 4,
        "normalized_fields": 0,
    }
    assert accounts_ds.bulk_upsert_calls == []
    assert accounts_ds.documents == {}
    assert products_ds.unset_calls == []
    assert "account" in products_ds.documents["P1"]


@pytest.mark.asyncio
async def test_migration_moves_embedded_account_and_is_idempotent() -> None:
    repository, products_ds, accounts_ds = _migration_fixture(
        [
            _product_doc(
                "P1",
                account={
                    "quantity": 5,
                    "cost": 100,
                    "price1": 1500,
                    "price2": 1600,
                    "price3": 1700,
                },
            ),
            _product_doc(
                "P2",
                account={
                    "quantity": 2,
                    "cost": 50,
                    "price1": 900,
                    "price2": 0,
                    "price3": 0,
                },
            ),
        ]
    )

    counts = await repository.migrate_legacy_product_accounts(batch_size=1)

    assert counts == {
        "products": 2,
        "accounts": 4,
        "normalized_fields": 0,
    }
    origin = accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]
    assert origin["quantity"] == 5
    assert origin["cost"] == 100
    assert origin["price1"] == 1500
    assert origin["price2"] == 1600
    assert origin["price3"] == 1700
    other = accounts_ds.documents[("P1", BRANCH_A)]
    assert other["quantity"] == 0
    assert other["cost"] == 0
    assert other["price1"] == 0
    assert "account" not in products_ds.documents["P1"]
    assert "account" not in products_ds.documents["P2"]
    assert len(products_ds.unset_calls) == 2

    # Idempotent: nothing left to migrate and existing quantities survive.
    accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] = 99
    second = await repository.migrate_legacy_product_accounts(batch_size=1)

    assert second == {
        "products": 0,
        "accounts": 0,
        "normalized_fields": 0,
    }
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 99
    assert len(accounts_ds.documents) == 4


@pytest.mark.asyncio
async def test_migration_preserves_negative_quantity_and_normalizes_prices() -> (
    None
):
    repository, _, accounts_ds = _migration_fixture(
        [
            _product_doc(
                "P1",
                account={
                    "quantity": -5,
                    "cost": -100,
                    "price1": -1,
                    "price2": "-3",
                    "price3": None,
                },
            )
        ]
    )

    counts = await repository.migrate_legacy_product_accounts()

    origin = accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]
    # Oversold stock stays negative; only cost/prices are clamped.
    assert origin["quantity"] == -5
    assert origin["cost"] == 0
    assert origin["price1"] == 0
    assert origin["price2"] == 0
    assert origin["price3"] == 0
    assert counts["normalized_fields"] == 4
