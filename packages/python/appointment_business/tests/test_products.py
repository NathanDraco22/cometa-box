from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.products import ProductPolicy
from appointment_business.core.tenant import reset_tenant, set_tenant
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.product_accounts import (
    ProductAccountsRepository,
)
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementInDb,
)
from appointment_business.repos.v1.products import (
    CreateProduct,
    ProductAccount,
    ProductInDb,
    ProductsRepository,
    QuantityAttempt,
    UpdateProduct,
    UpdateProductAccount,
)
from appointment_business.services.mongo_collections.v1.product_accounts_collection import (
    ProductAccountsCollection,
)


def _product_doc(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "id": "P1",
        "name": "Crema",
        "description": None,
        "code": "CR-1",
        "altCode": "",
        "productType": "item",
        "brandName": "Spa",
        "unitName": "unidad",
        "categoryName": "Cremas",
        "tags": [],
        "hasIva": False,
        "isActive": True,
        "durationMinutes": None,
        "mainImage": "",
        "extraImages": [],
        "account": {
            "cost": 100,
            "quantity": 4,
            "price1": 1000,
            "price2": 2000,
            "price3": 3000,
        },
        "searchPrefixes": [],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": False,
    }
    values.update(overrides)
    return values


def _set_path(target: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current = target
    for part in parts[:-1]:
        child = current.get(part)
        if not isinstance(child, dict):
            child = {}
            current[part] = child
        current = child
    current[parts[-1]] = value


class FakeProductsDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []
        self.paginate_calls: list[dict[str, Any]] = []
        self.search_calls: list[dict[str, Any]] = []
        self.by_ids_calls: list[list[str]] = []
        self.updates: list[dict[str, Any]] = []
        self.deleted: list[str] = []
        self.search_results: list[dict[str, Any]] = []

    async def create_product(
        self, product: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(product))
        self.documents[product["id"]] = deepcopy(product)
        return product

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
        return [
            deepcopy(document)
            for document in self.documents.values()
            if not document.get("isDeleted")
        ]

    async def get_product_by_id(
        self, product_id: str
    ) -> dict[str, Any] | None:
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
        for path, value in product.items():
            _set_path(document, path, value)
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


class FakeProductAccountsDataSource:
    def __init__(
        self,
        product_documents: list[dict[str, Any]] | None = None,
        branch_ids: list[str] | None = None,
    ) -> None:
        self.branch_ids = branch_ids or [ORIGIN_BRANCH_ID]
        self.documents: dict[tuple[str, str], dict[str, Any]] = {}
        self.created_calls: list[dict[str, Any]] = []
        self.bulk_upsert_calls: list[dict[str, Any]] = []
        self.upsert_calls: list[dict[str, Any]] = []
        self.quantity_attempts_calls: list[dict[str, Any]] = []
        self.increment_calls: list[dict[str, Any]] = []
        self.reset_calls: list[dict[str, Any]] = []

        for product in product_documents or []:
            account = product.get("account")
            if not account:
                continue
            for branch_id in self.branch_ids:
                self.documents[(product["id"], branch_id)] = {
                    "productId": product["id"],
                    "branchId": branch_id,
                    **deepcopy(account),
                    "createdAt": product.get("createdAt", 1),
                    "updatedAt": None,
                    "isDeleted": False,
                }

    async def create_many_product_accounts(
        self, product_accounts: list[dict[str, Any]], session: Any = None
    ) -> None:
        self.created_calls.append(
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
        document = self.documents.get((product_id, branch_id))
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def get_product_accounts_by_product_ids(
        self,
        product_ids: list[str],
        branch_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        return [
            deepcopy(document)
            for product_id in product_ids
            if (
                document := self.documents.get((product_id, branch_id))
            )
            is not None
            and not document.get("isDeleted")
        ]

    async def get_product_accounts_by_product(
        self, product_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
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
        key = (product_id, branch_id)
        document = self.documents.get(key)
        if document is None:
            document = {
                "productId": product_id,
                "branchId": branch_id,
                "quantity": 0,
                "cost": 0,
                "price1": 0,
                "price2": 0,
                "price3": 0,
                "createdAt": created_at or updated_at,
                "updatedAt": None,
                "isDeleted": False,
            }
        document.update(deepcopy(values))
        document["updatedAt"] = updated_at
        document["isDeleted"] = False
        self.documents[key] = document
        self.upsert_calls.append(
            {
                "productId": product_id,
                "branchId": branch_id,
                "values": deepcopy(values),
                "updated_at": updated_at,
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
                document = {
                    "productId": attempt["productId"],
                    "branchId": branch_id,
                    "quantity": 0,
                    "cost": 0,
                    "price1": 0,
                    "price2": 0,
                    "price3": 0,
                    "createdAt": updated_at,
                    "updatedAt": None,
                    "isDeleted": False,
                }
                self.documents[key] = document
            document["quantity"] += attempt["delta"]
            document["updatedAt"] = updated_at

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
        if delta < 0 and (
            document is None or document["quantity"] < -delta
        ):
            return None
        if document is None:
            document = {
                "productId": product_id,
                "branchId": branch_id,
                "quantity": 0,
                "cost": 0,
                "price1": 0,
                "price2": 0,
                "price3": 0,
                "createdAt": updated_at,
                "updatedAt": None,
                "isDeleted": False,
            }
            self.documents[key] = document
        document["quantity"] += delta
        document["updatedAt"] = updated_at
        return deepcopy(document)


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

    async def backfill_branch_accounts(
        self, branch_id: str, batch_size: int = 500
    ) -> int:
        return 0


class FakeProductMovementsRepository:
    def __init__(self) -> None:
        self.created: list[CreateProductMovement] = []

    async def create_product_movement(
        self,
        create: CreateProductMovement,
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> ProductMovementInDb:
        self.created.append(create)
        return ProductMovementInDb(
            id=f"PM-{len(self.created)}",
            createdAt=created_at or 1,
            **create.model_dump(),
        )


class FakeAppSettingsRepository:
    def __init__(self, enable_products_module: bool = False) -> None:
        self.settings = AppSettingInDb(
            generalChatId="",
            createdAt=1,
            enableProductsModule=enable_products_module,
        )

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


def _repository(
    datasource: FakeProductsDataSource | None = None,
    *,
    enable_products_module: bool = False,
    product_movements_repo: FakeProductMovementsRepository | None = None,
    branch_ids: list[str] | None = None,
) -> tuple[ProductsRepository, FakeProductsDataSource]:
    fake_ds = datasource or FakeProductsDataSource()
    movements_repo = product_movements_repo or FakeProductMovementsRepository()
    branches = branch_ids or [ORIGIN_BRANCH_ID]
    accounts_ds = FakeProductAccountsDataSource(
        list(fake_ds.documents.values()), branches
    )
    repository = ProductsRepository(
        fake_ds,  # type: ignore[arg-type]
        FakeAppSettingsRepository(enable_products_module),  # type: ignore[arg-type]
        movements_repo,  # type: ignore[arg-type]
        FakeBranchesRepository(branches),  # type: ignore[arg-type]
        ProductAccountsRepository(accounts_ds),  # type: ignore[arg-type]
    )
    return repository, fake_ds


def _account_document(
    repository: ProductsRepository, product_id: str, branch_id: str
) -> dict[str, Any]:
    accounts_ds = repository.product_accounts_repo.product_accounts_ds
    return accounts_ds.documents[(product_id, branch_id)]  # type: ignore[attr-defined]


def test_non_inventory_products_force_zero_quantity() -> None:
    service = CreateProduct(
        name="Corte",
        productType="service",
        account=ProductAccount(quantity=10),
    )
    non_inventory = CreateProduct(
        name="Consulta",
        productType="nonInventory",
        account=ProductAccount(quantity=8),
    )
    item = CreateProduct(
        name="Crema",
        productType="item",
        account=ProductAccount(quantity=7),
    )

    assert service.account.quantity == 0
    assert non_inventory.account.quantity == 0
    assert item.account.quantity == 7


def test_product_policy_inventory_and_module_rules() -> None:
    item = ProductPolicy(product_type="item", quantity=3)
    service = ProductPolicy(product_type="service")

    assert item.tracks_inventory() is True
    assert service.tracks_inventory() is False
    assert item.effective_quantity(5) == 5
    assert service.effective_quantity(5) == 0

    disabled = AppSettingInDb(generalChatId="", createdAt=1)
    enabled = AppSettingInDb(
        generalChatId="", createdAt=1, enableProductsModule=True
    )

    denied = item.validate_creation(disabled)
    assert denied.allowed is False
    assert denied.code == "PRODUCTS_MODULE_DISABLED"
    assert item.validate_creation(enabled).allowed is True
    assert service.validate_creation(disabled).allowed is True


def test_product_policy_stock_adjustment() -> None:
    item = ProductPolicy(product_type="item", quantity=3)
    service = ProductPolicy(product_type="service", quantity=0)

    assert item.validate_stock_adjustment(1).allowed is True
    assert item.validate_stock_adjustment(-3).allowed is True

    insufficient = item.validate_stock_adjustment(-4)
    assert insufficient.allowed is False
    assert insufficient.code == "INSUFFICIENT_STOCK"

    not_inventory = service.validate_stock_adjustment(1)
    assert not_inventory.allowed is False
    assert not_inventory.code == "PRODUCT_NOT_INVENTORY"


def test_product_policy_price_for_level() -> None:
    policy = ProductPolicy(
        product_type="item", price1=100, price2=200, price3=300
    )

    assert policy.price_for_level(1) == 100
    assert policy.price_for_level(2) == 200
    assert policy.price_for_level(3) == 300
    assert policy.price_for_level(4) == 0


@pytest.mark.asyncio
async def test_create_item_denied_when_products_module_disabled() -> None:
    repository, datasource = _repository(enable_products_module=False)

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_product(
            CreateProduct(
                name="Crema",
                productType="item",
                account=ProductAccount(quantity=4),
            )
        )

    assert error.value.code == "PRODUCTS_MODULE_DISABLED"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_create_service_succeeds_with_zero_quantity_and_prefixes() -> None:
    repository, _ = _repository(enable_products_module=False)

    product = await repository.create_product(
        CreateProduct(
            name="Masaje Relajante",
            code="SRV-1",
            brandName="Spa",
            unitName="sesion",
            categoryName="Masajes",
            tags=["relax"],
            productType="service",
            account=ProductAccount(quantity=12, price1=5000),
        )
    )

    assert product.account.quantity == 0
    assert product.account.price1 == 5000
    assert product.isDeleted is False
    assert "masa" in product.searchPrefixes
    assert "srv" in product.searchPrefixes
    assert "spa" in product.searchPrefixes
    assert "ses" in product.searchPrefixes
    assert "relax" in product.searchPrefixes
    account = _account_document(repository, product.id, ORIGIN_BRANCH_ID)
    assert account["quantity"] == 0


@pytest.mark.asyncio
async def test_create_item_succeeds_when_products_module_enabled() -> None:
    repository, _ = _repository(enable_products_module=True)

    product = await repository.create_product(
        CreateProduct(
            name="Crema",
            productType="item",
            account=ProductAccount(quantity=9, cost=250, price1=900),
        )
    )

    assert product.account.quantity == 9
    assert product.account.cost == 250
    account = _account_document(repository, product.id, ORIGIN_BRANCH_ID)
    assert account["quantity"] == 9


@pytest.mark.asyncio
async def test_update_merges_account_and_forces_zero_for_service() -> None:
    datasource = FakeProductsDataSource([_product_doc()])
    repository, _ = _repository(datasource, enable_products_module=True)

    updated = await repository.update_product_by_id(
        "P1", UpdateProduct(account=UpdateProductAccount(price1=1500))
    )

    assert updated is not None
    assert updated.account.price1 == 1500
    assert updated.account.cost == 100
    assert updated.account.quantity == 4
    assert updated.account.price2 == 2000
    assert updated.account.price3 == 3000

    as_service = await repository.update_product_by_id(
        "P1", UpdateProduct(productType="service")
    )

    assert as_service is not None
    assert as_service.productType == "service"
    assert as_service.account.quantity == 0
    assert as_service.account.price2 == 2000
    assert _account_document(repository, "P1", ORIGIN_BRANCH_ID)[
        "quantity"
    ] == 0


@pytest.mark.asyncio
async def test_adjust_stock_rules_and_update() -> None:
    datasource = FakeProductsDataSource(
        [
            _product_doc(id="ITEM", account={
                "cost": 100,
                "quantity": 10,
                "price1": 1000,
                "price2": 0,
                "price3": 0,
            }),
            _product_doc(id="LOW", account={
                "cost": 100,
                "quantity": 2,
                "price1": 1000,
                "price2": 0,
                "price3": 0,
            }),
            _product_doc(
                id="SERVICE",
                productType="service",
                account={
                    "cost": 0,
                    "quantity": 0,
                    "price1": 1000,
                    "price2": 0,
                    "price3": 0,
                },
            ),
        ]
    )
    repository, _ = _repository(datasource, enable_products_module=True)

    with pytest.raises(BusinessRuleException) as not_inventory:
        await repository.adjust_stock("SERVICE", 1)
    assert not_inventory.value.code == "PRODUCT_NOT_INVENTORY"

    with pytest.raises(BusinessRuleException) as insufficient:
        await repository.adjust_stock("LOW", -3)
    assert insufficient.value.code == "INSUFFICIENT_STOCK"

    adjusted = await repository.adjust_stock("ITEM", 5)

    assert adjusted is not None
    assert adjusted.account.quantity == 15
    assert _account_document(repository, "ITEM", ORIGIN_BRANCH_ID)[
        "quantity"
    ] == 15


@pytest.mark.asyncio
async def test_get_products_forwards_filters_to_datasource() -> None:
    repository, datasource = _repository()

    await repository.get_products(
        offset=5,
        limit=10,
        product_type="service",
        only_inventory=False,
        is_active=True,
        category_name="Masajes",
    )

    assert datasource.paginate_calls == [
        {
            "offset": 5,
            "limit": 10,
            "product_type": "service",
            "only_inventory": False,
            "is_active": True,
            "category_name": "Masajes",
        }
    ]


@pytest.mark.asyncio
async def test_search_and_get_by_ids_return_models() -> None:
    datasource = FakeProductsDataSource(
        [_product_doc(id="P1"), _product_doc(id="P2", name="Aceite")]
    )
    datasource.search_results = [_product_doc(id="P1")]
    repository, _ = _repository(datasource)

    found = await repository.search_products(
        "crema", product_type="item", only_inventory=True
    )
    by_ids = await repository.get_products_by_ids(["P1", "P2"])

    assert [product.id for product in found] == ["P1"]
    assert [product.id for product in by_ids] == ["P1", "P2"]
    assert all(isinstance(product, ProductInDb) for product in by_ids)
    assert datasource.search_calls == [
        {
            "text_query": "crema",
            "product_type": "item",
            "only_inventory": True,
        }
    ]
    assert datasource.by_ids_calls == [["P1", "P2"]]


@pytest.mark.asyncio
async def test_delete_returns_soft_deleted_model() -> None:
    datasource = FakeProductsDataSource([_product_doc()])
    repository, _ = _repository(datasource)

    deleted = await repository.delete_product_by_id("P1")

    assert deleted is not None
    assert deleted.isDeleted is True
    assert deleted.updatedAt is not None
    assert datasource.deleted == ["P1"]


@pytest.mark.asyncio
async def test_adjust_stock_records_add_and_remove_product_movements() -> None:
    datasource = FakeProductsDataSource(
        [
            _product_doc(
                id="ITEM",
                name="Crema Facial",
                account={
                    "cost": 100,
                    "quantity": 10,
                    "price1": 1000,
                    "price2": 0,
                    "price3": 0,
                },
            )
        ]
    )
    movements_repo = FakeProductMovementsRepository()
    repository, _ = _repository(
        datasource,
        enable_products_module=True,
        product_movements_repo=movements_repo,
        branch_ids=[ORIGIN_BRANCH_ID, "BR-0001"],
    )

    token = set_tenant("tenant_demo", branch_id="BR-0001")
    try:
        added = await repository.adjust_stock("ITEM", 4)
        removed = await repository.adjust_stock("ITEM", -3)
    finally:
        reset_tenant(token)

    assert added is not None
    assert added.account.quantity == 14
    assert removed is not None
    assert removed.account.quantity == 11
    assert len(movements_repo.created) == 2

    add_move, remove_move = movements_repo.created
    assert add_move.branchId == "BR-0001"
    assert add_move.documentId is None
    assert add_move.productId == "ITEM"
    assert add_move.productName == "Crema Facial"
    assert add_move.type == "in"
    assert add_move.subType == "add"
    assert add_move.quantity == 4

    assert remove_move.branchId == "BR-0001"
    assert remove_move.documentId is None
    assert remove_move.productId == "ITEM"
    assert remove_move.type == "out"
    assert remove_move.subType == "remove"
    assert remove_move.quantity == 3


@pytest.mark.asyncio
async def test_adjust_stock_defaults_movement_branch_to_origin_branch() -> None:
    datasource = FakeProductsDataSource([_product_doc(id="ITEM")])
    movements_repo = FakeProductMovementsRepository()
    repository, _ = _repository(
        datasource,
        enable_products_module=True,
        product_movements_repo=movements_repo,
    )

    await repository.adjust_stock("ITEM", 2)

    assert len(movements_repo.created) == 1
    assert movements_repo.created[0].branchId == ORIGIN_BRANCH_ID


@pytest.mark.asyncio
async def test_apply_quantity_attempts_updates_branch_accounts() -> None:
    datasource = FakeProductsDataSource(
        [
            _product_doc(
                id="P1",
                account={
                    "cost": 100,
                    "quantity": 10,
                    "price1": 1000,
                    "price2": 0,
                    "price3": 0,
                },
            ),
            _product_doc(
                id="P2",
                account={
                    "cost": 100,
                    "quantity": 2,
                    "price1": 1000,
                    "price2": 0,
                    "price3": 0,
                },
            ),
        ]
    )
    repository, _ = _repository(datasource, enable_products_module=True)

    await repository.apply_quantity_attempts(
        [
            QuantityAttempt(productId="P1", delta=-3),
            QuantityAttempt(productId="P2", delta=5),
            QuantityAttempt(productId="MISSING", delta=-1),
            QuantityAttempt(productId="P1", delta=0),
        ],
        ORIGIN_BRANCH_ID,
        updated_at=999,
        session="S1",
    )

    accounts_ds = repository.product_accounts_repo.product_accounts_ds
    assert accounts_ds.documents[("P1", ORIGIN_BRANCH_ID)]["quantity"] == 7  # type: ignore[attr-defined]
    assert accounts_ds.documents[("P2", ORIGIN_BRANCH_ID)]["quantity"] == 7  # type: ignore[attr-defined]
    assert accounts_ds.quantity_attempts_calls[0]["updated_at"] == 999  # type: ignore[attr-defined]
    assert accounts_ds.quantity_attempts_calls[0]["session"] == "S1"  # type: ignore[attr-defined]
    assert accounts_ds.quantity_attempts_calls[0]["branch_id"] == ORIGIN_BRANCH_ID  # type: ignore[attr-defined]
    assert len(accounts_ds.quantity_attempts_calls[0]["attempts"]) == 3  # type: ignore[attr-defined]


@pytest.mark.asyncio
async def test_product_accounts_collection_apply_quantity_attempts_consolidates_bulk_write(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeBulkCollection:
        def __init__(self) -> None:
            self.bulk_calls: list[tuple[list[Any], Any]] = []
            self.find_one_called = False

        async def find_one(self, *args: Any, **kwargs: Any) -> None:
            self.find_one_called = True

        async def bulk_write(
            self, operations: list[Any], session: Any = None
        ) -> None:
            self.bulk_calls.append((operations, session))

    fake_mongo = FakeBulkCollection()
    collection = ProductAccountsCollection()
    monkeypatch.setattr(
        ProductAccountsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    await collection.apply_quantity_attempts(
        [
            {"productId": "P1", "delta": -2},
            {"productId": "P1", "delta": 5},
            {"productId": "P2", "delta": 4},
            {"productId": "P2", "delta": -4},
            {"productId": "P3", "delta": 0},
        ],
        "BR-0001",
        updated_at=123456,
        session="SESSION-1",
    )

    assert fake_mongo.find_one_called is False
    assert len(fake_mongo.bulk_calls) == 1
    operations, session = fake_mongo.bulk_calls[0]
    assert session == "SESSION-1"
    assert len(operations) == 1
    op = operations[0]
    assert op._filter == {
        "productId": "P1",
        "branchId": "BR-0001",
    }
    assert op._doc == {
        "$inc": {"quantity": 3},
        "$set": {"updatedAt": 123456, "isDeleted": False},
        "$setOnInsert": {
            "createdAt": 123456,
            "cost": 0,
            "price1": 0,
            "price2": 0,
            "price3": 0,
        },
    }
