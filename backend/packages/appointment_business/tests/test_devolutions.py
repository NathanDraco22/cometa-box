from contextlib import asynccontextmanager
from copy import deepcopy
from types import SimpleNamespace
from typing import Any, Self

import pytest
from pydantic import ValidationError

from appointment_business.core.devolutions import (
    cancel_devolution,
    complete_devolution,
    create_devolution,
)
from appointment_business.core.devolutions.pipeline.build_pipeline import (
    build_cancel_devolution_pipeline,
    build_complete_devolution_pipeline,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.devolutions import DevolutionPolicy
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.clients.models.client_model import (
    ClientInDb,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionsRepository,
    UpdateDevolution,
)
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.products import (
    ProductAccount,
    ProductInDb,
    UpdateProduct,
)
from appointment_business.repos.v1.users import UserInDb


class FakeSessionTransaction:
    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    async def start_transaction(self) -> FakeSessionTransaction:
        return FakeSessionTransaction()


@asynccontextmanager
async def fake_session_factory():
    yield FakeSession()


def _user(user_id: str = "U1") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        createdAt=1_700_000_000_000,
    )


def _client() -> ClientInDb:
    return ClientInDb(
        id="C1",
        fullName="Ana Pérez",
        phone="88888888",
        email="ana@example.com",
        createdAt=1,
    )


def _client_info() -> ClientInfo:
    return ClientInfo(
        id="C1",
        fullName="Ana Pérez",
        phone="88888888",
        email="ana@example.com",
    )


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
    price: int = 1000,
    cost: int = 200,
    *,
    product_id: str = "P1",
    product_type: str = "item",
) -> SaleItem:
    return SaleItem(
        product=_product_item(product_id, product_type),
        quantity=quantity,
        cost=cost,
        price=price,
    )


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "taxRate": 0,
        "enableProductsModule": True,
        "enableBillingModule": True,
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _invoice(
    invoice_id: str = "I1",
    *,
    status: str = "completed",
    items: list[SaleItem] | None = None,
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber="FAC-000001",
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        saleItems=items or [],
        status=status,  # type: ignore[arg-type]
        total=sum(item.quantity * item.price for item in items or []),
        createdAt=1,
    )


def _product(
    product_id: str = "P1",
    quantity: int = 10,
    product_type: str = "item",
) -> ProductInDb:
    return ProductInDb(
        id=product_id,
        name=f"Producto {product_id}",
        productType=product_type,  # type: ignore[arg-type]
        account=ProductAccount(
            quantity=quantity,
            cost=200,
            price1=1000,
        ),
        createdAt=1,
    )


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb | None = None) -> None:
        self.settings = settings or _settings()

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


class FakeClientsRepository:
    def __init__(self, client: ClientInDb | None = None) -> None:
        self.client = client or _client()

    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        if self.client.id != client_id:
            return None
        return self.client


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


class FakeInvoicesRepository:
    def __init__(
        self,
        invoices: list[InvoiceInDb] | None = None,
        clients_repo: FakeClientsRepository | None = None,
    ) -> None:
        self.invoices = {invoice.id: invoice for invoice in invoices or []}
        self.clients_repo = clients_repo or FakeClientsRepository()

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        return self.invoices.get(invoice_id)


class FakeProductsRepository:
    def __init__(self, products: list[ProductInDb] | None = None) -> None:
        self.products: dict[str, ProductInDb] = {
            product.id: product for product in products or []
        }
        self.loaded: list[str] = []
        self.updates: list[tuple[str, UpdateProduct]] = []

    async def get_product_by_id(
        self, product_id: str, session: Any = None
    ) -> ProductInDb | None:
        self.loaded.append(product_id)
        return self.products.get(product_id)

    async def update_product_by_id(
        self,
        product_id: str,
        update: UpdateProduct,
        session: Any = None,
    ) -> ProductInDb | None:
        product = self.products.get(product_id)
        if product is None:
            return None

        self.updates.append((product_id, deepcopy(update)))
        account = product.account
        if update.account is not None and update.account.quantity is not None:
            account = account.model_copy(
                update={"quantity": update.account.quantity}
            )
        updated = product.model_copy(update={"account": account})
        self.products[product_id] = updated
        return updated

    async def apply_quantity_attempts(
        self,
        attempts: list[Any],
        branch_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        for attempt in attempts:
            product = self.products.get(attempt.productId)
            if product is None or product.productType != "item":
                continue
            account = product.account.model_copy(
                update={"quantity": product.account.quantity + attempt.delta}
            )
            self.products[attempt.productId] = product.model_copy(
                update={"account": account, "updatedAt": updated_at}
            )


class FakeProductMovementsRepository:
    def __init__(self) -> None:
        self.created_batches: list[list[Any]] = []

    async def create_movements_batch(
        self,
        movements: list[Any],
        *,
        session: Any = None,
        created_at: int | None = None,
    ) -> list[Any]:
        self.created_batches.append(list(movements))
        return list(movements)


class FakeDevolutionsDataSource:
    def __init__(self) -> None:
        self.documents: dict[str, dict[str, Any]] = {}
        self.created: list[dict[str, Any]] = []
        self.updates: list[dict[str, Any]] = []

    async def create_devolution(
        self, devolution: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(devolution))
        self.documents[devolution["id"]] = deepcopy(devolution)
        return devolution

    async def get_devolution_by_id(
        self, devolution_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(devolution_id)
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def get_devolution_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        for document in self.documents.values():
            if (
                document.get("docNumber") == doc_number
                and not document.get("isDeleted")
            ):
                return deepcopy(document)
        return None

    async def get_devolutions(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        original_invoice_id: str | None = None,
        status: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        results = []
        for document in self.documents.values():
            if document.get("isDeleted"):
                continue
            if client_id is not None and document.get("clientId") != client_id:
                continue
            if (
                original_invoice_id is not None
                and document.get("originalInvoiceId") != original_invoice_id
            ):
                continue
            if status is not None and document.get("status") != status:
                continue
            if exclude_cancelled and document.get("status") == "cancelled":
                continue
            results.append(deepcopy(document))
        return results[offset : offset + limit if limit is not None else None]

    async def get_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        return [
            deepcopy(document)
            for document in self.documents.values()
            if document.get("originalInvoiceId") == invoice_id
            and not document.get("isDeleted")
        ]

    async def get_completed_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        return [
            deepcopy(document)
            for document in self.documents.values()
            if document.get("originalInvoiceId") == invoice_id
            and document.get("status") == "completed"
            and not document.get("isDeleted")
        ]

    async def update_devolution_by_id(
        self,
        devolution_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(devolution_id)
        if document is None or document.get("isDeleted"):
            return None
        self.updates.append(deepcopy(data))
        document.update(deepcopy(data))
        return deepcopy(document)

    async def delete_devolution_by_id(
        self, devolution_id: str
    ) -> dict[str, Any] | None:
        document = self.documents.get(devolution_id)
        if document is None or document.get("isDeleted"):
            return None
        document["isDeleted"] = True
        return deepcopy(document)


class Harness:
    def __init__(
        self,
        *,
        invoice: InvoiceInDb,
        products: list[ProductInDb] | None = None,
        settings: AppSettingInDb | None = None,
    ) -> None:
        self.datasource = FakeDevolutionsDataSource()
        self.counters = FakeCountersRepository()
        self.invoices_repo = FakeInvoicesRepository([invoice])
        self.products_repo = FakeProductsRepository(
            products or [_product()]
        )
        self.product_movements_repo = FakeProductMovementsRepository()
        self.settings_repo = FakeAppSettingsRepository(settings)
        self.repository = DevolutionsRepository(
            self.datasource,  # type: ignore[arg-type]
            self.invoices_repo,  # type: ignore[arg-type]
            self.products_repo,  # type: ignore[arg-type]
            self.counters,  # type: ignore[arg-type]
            self.settings_repo,  # type: ignore[arg-type]
        )

    def complete_pipeline(self):
        return build_complete_devolution_pipeline(
            devolutions_repo=self.repository,
            invoices_repo=self.invoices_repo,  # type: ignore[arg-type]
            products_repo=self.products_repo,  # type: ignore[arg-type]
            app_settings_repo=self.settings_repo,  # type: ignore[arg-type]
            product_movements_repo=self.product_movements_repo,  # type: ignore[arg-type]
        )

    def cancel_pipeline(self):
        return build_cancel_devolution_pipeline(
            devolutions_repo=self.repository,
            products_repo=self.products_repo,  # type: ignore[arg-type]
            product_movements_repo=self.product_movements_repo,  # type: ignore[arg-type]
        )


def test_policy_validate_items_respects_sold_and_previously_returned() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])

    allowed = DevolutionPolicy.validate_devolution_items(
        invoice, [_sale_item(quantity=3)], {"P1": 2}
    )
    assert allowed.allowed is True

    denied = DevolutionPolicy.validate_devolution_items(
        invoice, [_sale_item(quantity=4)], {"P1": 2}
    )
    assert denied.allowed is False
    assert denied.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"


def test_policy_validate_items_rejects_empty_missing_and_not_completed() -> None:
    completed = _invoice(items=[_sale_item(quantity=2)])

    empty = DevolutionPolicy.validate_devolution_items(completed, [], {})
    assert empty.allowed is False
    assert empty.code == "DEVOLUTION_EMPTY_ITEMS"

    missing = DevolutionPolicy.validate_devolution_items(
        completed, [_sale_item(quantity=1, product_id="PX")], {}
    )
    assert missing.allowed is False
    assert missing.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"

    draft = _invoice(status="draft", items=[_sale_item(quantity=2)])
    not_completed = DevolutionPolicy.validate_devolution_items(
        draft, [_sale_item(quantity=1)], {}
    )
    assert not_completed.allowed is False
    assert not_completed.code == "DEVOLUTION_INVOICE_NOT_COMPLETED"

    duplicated = DevolutionPolicy.validate_devolution_items(
        _invoice(items=[_sale_item(quantity=3)]),
        [_sale_item(quantity=2), _sale_item(quantity=2)],
        {},
    )
    assert duplicated.allowed is False
    assert duplicated.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"


def test_policy_state_transitions_and_stock_flag() -> None:
    assert DevolutionPolicy.can_complete("pending").allowed is True
    for status in ("completed", "cancelled"):
        decision = DevolutionPolicy.can_complete(status)
        assert decision.allowed is False
        assert decision.code == "DEVOLUTION_NOT_PENDING"

    assert DevolutionPolicy.can_cancel("pending").allowed is True
    assert DevolutionPolicy.can_cancel("completed").allowed is True
    cancelled = DevolutionPolicy.can_cancel("cancelled")
    assert cancelled.allowed is False
    assert cancelled.code == "DEVOLUTION_ALREADY_CANCELLED"

    assert DevolutionPolicy.should_restore_stock(_sale_item()) is True
    assert (
        DevolutionPolicy.should_restore_stock(
            _sale_item(product_type="service")
        )
        is False
    )


def test_create_devolution_model_rejects_cancelled() -> None:
    with pytest.raises(ValidationError):
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            status="cancelled",  # type: ignore[arg-type]
        )


@pytest.mark.asyncio
async def test_create_pending_builds_document_without_restoring_stock() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice)

    result = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2, price=1000, cost=200)],
            description="Devolución parcial",
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    assert result.docNumber == "DEV-000001"
    assert result.status == "pending"
    assert result.total == 2000
    assert result.totalCost == 400
    assert result.completedAt is None
    assert result.clientInfo.fullName == "Ana Pérez"
    assert "dev-000001" in result.searchPrefixes
    assert "fac-000001" in result.searchPrefixes
    assert "ana" in result.searchPrefixes
    assert harness.counters.keys == ["devolution"]
    assert harness.products_repo.updates == []
    assert harness.products_repo.loaded == []
    assert harness.datasource.created[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_create_completed_restores_stock() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    result = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )

    assert result.status == "completed"
    assert result.completedAt is not None
    assert result.completedBy is not None
    assert result.completedBy.id == "U1"
    assert harness.products_repo.products["P1"].account.quantity == 12


@pytest.mark.asyncio
async def test_complete_pending_restores_stock() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=3)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    result = await complete_devolution(
        pending.id,
        _user("U-COMPLETE"),
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )

    assert result.status == "completed"
    assert result.completedAt is not None
    assert result.completedBy is not None
    assert result.completedBy.id == "U-COMPLETE"
    assert harness.products_repo.products["P1"].account.quantity == 13


@pytest.mark.asyncio
async def test_complete_denies_quantity_exceeding_sold() -> None:
    invoice = _invoice(items=[_sale_item(quantity=2)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=3)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    with pytest.raises(BusinessRuleException) as error:
        await complete_devolution(
            pending.id,
            _user(),
            pipeline=harness.complete_pipeline(),
            session_factory=fake_session_factory,
        )

    assert error.value.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"
    assert harness.products_repo.updates == []


@pytest.mark.asyncio
async def test_complete_denies_product_missing_from_invoice() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1, product_id="PX")],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    with pytest.raises(BusinessRuleException) as error:
        await complete_devolution(
            pending.id,
            _user(),
            pipeline=harness.complete_pipeline(),
            session_factory=fake_session_factory,
        )

    assert error.value.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"


@pytest.mark.asyncio
async def test_previous_completed_devolution_reduces_available_quantity() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )
    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=4)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    with pytest.raises(BusinessRuleException) as error:
        await complete_devolution(
            pending.id,
            _user(),
            pipeline=harness.complete_pipeline(),
            session_factory=fake_session_factory,
        )

    assert error.value.code == "DEVOLUTION_QTY_EXCEEDS_SOLD"

    allowed = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=3)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )
    assert allowed.status == "completed"
    assert harness.products_repo.products["P1"].account.quantity == 15


@pytest.mark.asyncio
async def test_service_items_do_not_restore_stock() -> None:
    invoice = _invoice(
        items=[_sale_item(quantity=2, product_type="service")]
    )
    harness = Harness(
        invoice=invoice, products=[_product(quantity=0, product_type="service")]
    )

    result = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2, product_type="service")],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )

    assert result.status == "completed"
    assert harness.products_repo.loaded == []
    assert harness.products_repo.updates == []
    assert harness.products_repo.products["P1"].account.quantity == 0


@pytest.mark.asyncio
async def test_cancel_completed_reverts_restored_stock() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    completed = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )
    assert harness.products_repo.products["P1"].account.quantity == 12

    result = await cancel_devolution(
        completed.id,
        _user("U-CANCEL"),
        "Cliente devolvió el producto",
        pipeline=harness.cancel_pipeline(),
        session_factory=fake_session_factory,
    )

    assert result.status == "cancelled"
    assert result.cancelledAt is not None
    assert result.cancelledBy is not None
    assert result.cancelledBy.id == "U-CANCEL"
    assert result.cancellationReason == "Cliente devolvió el producto"
    assert harness.products_repo.products["P1"].account.quantity == 10


@pytest.mark.asyncio
async def test_cancel_pending_does_not_touch_stock() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    result = await cancel_devolution(
        pending.id,
        _user(),
        "Ya no aplica",
        pipeline=harness.cancel_pipeline(),
        session_factory=fake_session_factory,
    )

    assert result.status == "cancelled"
    assert harness.products_repo.updates == []
    assert harness.products_repo.products["P1"].account.quantity == 10


@pytest.mark.asyncio
async def test_cancel_completed_reverts_stock_via_quantity_attempts_and_logs_movement() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    completed = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=2)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )
    assert len(harness.product_movements_repo.created_batches) == 1
    assert harness.product_movements_repo.created_batches[0][0].subType == "devolution"

    cancelled = await cancel_devolution(
        completed.id,
        _user(),
        "Reversión",
        pipeline=harness.cancel_pipeline(),
        session_factory=fake_session_factory,
    )
    assert cancelled.status == "cancelled"
    assert harness.products_repo.products["P1"].account.quantity == 10
    assert len(harness.product_movements_repo.created_batches) == 2
    cancel_movement = harness.product_movements_repo.created_batches[1][0]
    assert cancel_movement.type == "out"
    assert cancel_movement.subType == "devolution_cancellation"
    assert cancel_movement.quantity == 2


@pytest.mark.asyncio
async def test_cancel_already_cancelled_is_denied() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )
    await cancel_devolution(
        pending.id, _user(), pipeline=harness.cancel_pipeline(),
        session_factory=fake_session_factory,
    )

    with pytest.raises(BusinessRuleException) as error:
        await cancel_devolution(
            pending.id,
            _user(),
            pipeline=harness.cancel_pipeline(),
            session_factory=fake_session_factory,
        )

    assert error.value.code == "DEVOLUTION_ALREADY_CANCELLED"


@pytest.mark.asyncio
async def test_complete_missing_devolution_raises_not_found() -> None:
    harness = Harness(invoice=_invoice(items=[_sale_item()]))

    with pytest.raises(NotFoundException) as error:
        await complete_devolution(
            "MISSING",
            _user(),
            pipeline=harness.complete_pipeline(),
            session_factory=fake_session_factory,
        )

    assert error.value.code == "DEVOLUTION_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_from_not_completed_invoice_is_denied() -> None:
    invoice = _invoice(status="draft", items=[_sale_item()])
    harness = Harness(invoice=invoice)

    with pytest.raises(BusinessRuleException) as error:
        await create_devolution(
            CreateDevolution(
                clientId="C1",
                originalInvoiceId="I1",
                returnedItems=[_sale_item()],
                status="pending",
            ),
            _user(),
            devolutions_repo=harness.repository,
        )

    assert error.value.code == "DEVOLUTION_INVOICE_NOT_COMPLETED"
    assert harness.datasource.created == []


@pytest.mark.asyncio
async def test_repository_filters_and_completed_lookup() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1)],
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )
    completed = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )

    by_invoice = await harness.repository.get_devolutions_by_invoice("I1")
    completed_by_invoice = (
        await harness.repository.get_completed_devolutions_by_invoice("I1")
    )

    assert {d.id for d in by_invoice} == {pending.id, completed.id}
    assert [d.id for d in completed_by_invoice] == [completed.id]

    listed = await harness.repository.get_devolutions(
        client_id="C1",
        original_invoice_id="I1",
        status="pending",
        exclude_cancelled=True,
        limit=10,
        offset=0,
    )
    assert [d.id for d in listed] == [pending.id]

    by_doc = await harness.repository.get_devolution_by_doc_number(
        completed.docNumber
    )
    assert by_doc is not None
    assert by_doc.id == completed.id


@pytest.mark.asyncio
async def test_update_pending_devolution_recomputes_totals() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice)

    pending = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1)],
            description="Original",
            status="pending",
        ),
        _user(),
        devolutions_repo=harness.repository,
    )

    updated = await harness.repository.update_devolution(
        pending.id,
        UpdateDevolution(
            description="Ajustada",
            returnedItems=[_sale_item(quantity=2, price=500, cost=100)],
        ),
    )

    assert updated.description == "Ajustada"
    assert updated.returnedItems[0].quantity == 2
    assert updated.total == 1000
    assert updated.totalCost == 200
    assert updated.updatedAt is not None


@pytest.mark.asyncio
async def test_update_non_pending_devolution_is_denied() -> None:
    invoice = _invoice(items=[_sale_item(quantity=5)])
    harness = Harness(invoice=invoice, products=[_product(quantity=10)])

    completed = await create_devolution(
        CreateDevolution(
            clientId="C1",
            originalInvoiceId="I1",
            returnedItems=[_sale_item(quantity=1)],
            status="completed",
        ),
        _user(),
        devolutions_repo=harness.repository,
        pipeline=harness.complete_pipeline(),
        session_factory=fake_session_factory,
    )

    with pytest.raises(BusinessRuleException) as error:
        await harness.repository.update_devolution(
            completed.id,
            UpdateDevolution(description="No permitida"),
        )

    assert error.value.code == "DEVOLUTION_NOT_PENDING"


@pytest.mark.asyncio
async def test_update_missing_devolution_raises_not_found() -> None:
    harness = Harness(invoice=_invoice(items=[_sale_item()]))

    with pytest.raises(NotFoundException) as error:
        await harness.repository.update_devolution(
            "MISSING",
            UpdateDevolution(description="Nada"),
        )

    assert error.value.code == "DEVOLUTION_NOT_FOUND"
