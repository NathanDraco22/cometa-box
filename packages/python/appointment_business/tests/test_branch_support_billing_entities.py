from types import SimpleNamespace
from typing import Any, Self

import pytest

from appointment_business.core.default_values.create_default_branch import (
    ORIGIN_BRANCH_ID,
)
from appointment_business.core.devolutions.pipeline.context import (
    CompleteDevolutionContext,
)
from appointment_business.core.devolutions.pipeline.steps import (
    LoadOriginalInvoiceAndPriorDevolutionsStep,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.invoices.pipeline.context import (
    CompleteInvoiceContext,
)
from appointment_business.core.invoices.pipeline.steps.receipt_steps import (
    CreateMixedReceiptsStep,
)
from appointment_business.repos.v1.app_settings import AppSettingInDb
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementsRepository,
    CashMovementTotals,
    CreateCashMovement,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    MixedPaymentPart,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionInDb,
    DevolutionsRepository,
)
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoiceInDb,
    InvoicesRepository,
    InvoiceTotals,
    ProductSalesTotal,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
    ReceiptInDb,
    ReceiptsRepository,
    ReceiptTotals,
)
from appointment_business.repos.v1.users import UserInDb
from appointment_business.services.mongo_collections.v1 import (
    CashMovementsCollection,
    DevolutionsCollection,
    InvoicesCollection,
    ReceiptsCollection,
)


def _user() -> UserInDb:
    return UserInDb(
        id="USR-1",
        username="cashier",
        fullName="Cashier User",
        password="hashed",
        role="admin",
        createdAt=1_700_000_000_000,
    )


def _client_info() -> ClientInfo:
    return ClientInfo(
        id="CLI-1",
        fullName="Ana Perez",
        phone="5551234",
        email="ana@example.com",
    )


def _user_info() -> UserInfo:
    return UserInfo(
        id="USR-1",
        username="cashier",
        fullName="Cashier User",
    )


def _sale_item() -> SaleItem:
    return SaleItem(
        product=ProductItem(
            id="PRD-1",
            name="Shampoo",
            productType="item",
        ),
        quantity=2,
        price=500,
        cost=200,
        total=1000,
    )


class FakeCursor:
    def __init__(self, docs: list[dict[str, Any]] | None = None) -> None:
        self.docs = docs or []

    def sort(self, *_args: Any, **_kwargs: Any) -> Self:
        return self

    def skip(self, _offset: int) -> Self:
        return self

    def limit(self, _limit: int) -> Self:
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        return list(self.docs)

    async def close(self) -> None:
        return None


class FakeMotorCollection:
    def __init__(self) -> None:
        self.last_find_query: dict[str, Any] | None = None
        self.last_aggregate_pipeline: list[dict[str, Any]] | None = None
        self.created_index_names: list[str] = []

    async def index_information(self) -> dict[str, Any]:
        return {}

    async def drop_index(self, _name: str) -> None:
        return None

    async def create_indexes(self, indexes: list[Any]) -> list[str]:
        for idx in indexes:
            name = idx.document.get("name")
            if name:
                self.created_index_names.append(name)
        return self.created_index_names

    def find(
        self, query: dict[str, Any], *_args: Any, **_kwargs: Any
    ) -> FakeCursor:
        self.last_find_query = query
        return FakeCursor([])

    async def aggregate(
        self, pipeline: list[dict[str, Any]], **_kwargs: Any
    ) -> FakeCursor:
        self.last_aggregate_pipeline = pipeline
        return FakeCursor([])


def test_billing_models_default_and_legacy_branch_id() -> None:
    create_inv = CreateInvoice(clientId="CLI-1")
    assert create_inv.branchId == ORIGIN_BRANCH_ID

    legacy_inv = InvoiceInDb.model_validate(
        {
            "id": "INV-1",
            "docNumber": "FAC-000001",
            "clientId": "CLI-1",
            "clientInfo": _client_info().model_dump(),
            "createdBy": _user_info().model_dump(),
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_inv.branchId == ORIGIN_BRANCH_ID

    create_rec = CreateReceipt(
        clientId="CLI-1",
        paymentMethod="cash",
        total=1000,
    )
    assert create_rec.branchId == ORIGIN_BRANCH_ID

    legacy_rec = ReceiptInDb.model_validate(
        {
            "id": "REC-1",
            "docNumber": "REC-000001",
            "clientId": "CLI-1",
            "clientInfo": _client_info().model_dump(),
            "paymentMethod": "cash",
            "total": 1000,
            "createdBy": _user_info().model_dump(),
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_rec.branchId == ORIGIN_BRANCH_ID

    create_dev = CreateDevolution(
        clientId="CLI-1",
        originalInvoiceId="INV-1",
    )
    assert create_dev.branchId == ORIGIN_BRANCH_ID

    legacy_dev = DevolutionInDb.model_validate(
        {
            "id": "DEV-1",
            "docNumber": "DEV-000001",
            "clientId": "CLI-1",
            "clientInfo": _client_info().model_dump(),
            "originalInvoiceId": "INV-1",
            "originalInvoiceDocNumber": "FAC-000001",
            "createdBy": _user_info().model_dump(),
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_dev.branchId == ORIGIN_BRANCH_ID

    create_mov = CreateCashMovement(
        type="in",
        amount=500,
        reason="Apertura",
    )
    assert create_mov.branchId == ORIGIN_BRANCH_ID

    legacy_mov = CashMovementInDb.model_validate(
        {
            "id": "MOV-1",
            "docNumber": "MOV-000001",
            "type": "in",
            "amount": 500,
            "reason": "Apertura",
            "createdBy": _user_info().model_dump(),
            "createdAt": 1_700_000_000_000,
        }
    )
    assert legacy_mov.branchId == ORIGIN_BRANCH_ID


@pytest.mark.asyncio
async def test_collections_indexes_and_legacy_branch_filters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_motor = FakeMotorCollection()

    for col_cls in (
        InvoicesCollection,
        ReceiptsCollection,
        DevolutionsCollection,
        CashMovementsCollection,
    ):
        monkeypatch.setattr(
            col_cls,
            "_collection",
            property(lambda _self, fm=fake_motor: fm),
        )

    inv_col = InvoicesCollection()
    await inv_col.create_indexes()
    assert "ix_invoices_branch_created" in fake_motor.created_index_names
    assert (
        "ix_invoices_branch_status_created" in fake_motor.created_index_names
    )
    assert "ix_invoices_branch_product" in fake_motor.created_index_names

    await inv_col.fetch_paginated_invoices(branch_id=ORIGIN_BRANCH_ID)
    assert fake_motor.last_find_query is not None
    assert fake_motor.last_find_query["$or"] == [
        {"branchId": ORIGIN_BRANCH_ID},
        {"branchId": {"$exists": False}},
    ]

    await inv_col.fetch_pending_invoices_by_client("CLI-1", branch_id="BR-0001")
    assert fake_motor.last_find_query["branchId"] == "BR-0001"

    await inv_col.fetch_product_sales(branch_id="BR-0002")
    assert fake_motor.last_aggregate_pipeline is not None
    assert fake_motor.last_aggregate_pipeline[0]["$match"]["branchId"] == "BR-0002"

    rec_col = ReceiptsCollection()
    await rec_col.create_indexes()
    assert "ix_receipts_branch_created" in fake_motor.created_index_names
    await rec_col.fetch_paginated_receipts(branch_id="BR-0001")
    assert fake_motor.last_find_query["branchId"] == "BR-0001"

    dev_col = DevolutionsCollection()
    await dev_col.create_indexes()
    assert "ix_devolutions_branch_created" in fake_motor.created_index_names
    await dev_col.fetch_paginated_devolutions(branch_id=ORIGIN_BRANCH_ID)
    assert fake_motor.last_find_query["$or"] == [
        {"branchId": ORIGIN_BRANCH_ID},
        {"branchId": {"$exists": False}},
    ]

    mov_col = CashMovementsCollection()
    await mov_col.create_indexes()
    assert "ix_cash_movements_branch_created" in fake_motor.created_index_names
    assert (
        "ix_cash_movements_branch_created_by_created"
        in fake_motor.created_index_names
    )
    await mov_col.fetch_paginated_cash_movements(branch_id="BR-0003")
    assert fake_motor.last_find_query["branchId"] == "BR-0003"


@pytest.mark.asyncio
async def test_invoice_mixed_receipts_inherit_branch_id_and_repo_filters() -> None:
    created_receipts: list[CreateReceipt] = []

    class FakeReceiptsRepo:
        async def create_receipt(
            self,
            create: CreateReceipt,
            created_by: UserInDb,
            session: Any = None,
            *,
            apply_payments: bool = True,
            bank_account_snapshot: Any = None,
        ) -> ReceiptInDb:
            created_receipts.append(create)
            return ReceiptInDb(
                id="REC-1",
                docNumber="REC-000001",
                branchId=create.branchId,
                clientId=create.clientId,
                clientInfo=_client_info(),
                appliedInvoices=create.appliedInvoices,
                paymentMethod=create.paymentMethod,
                total=create.total,
                isMixedPayment=create.isMixedPayment,
                createdBy=_user_info(),
                createdAt=1_700_000_000_000,
            )

    invoice = InvoiceInDb(
        id="INV-1",
        docNumber="FAC-000001",
        branchId="BR-0005",
        clientId="CLI-1",
        clientInfo=_client_info(),
        paymentType="mixed",
        mixedPayments=[
            MixedPaymentPart(method="cash", amount=600),
            MixedPaymentPart(method="card", amount=400, bankReference="REF1"),
        ],
        total=1000,
        createdBy=_user_info(),
        createdAt=1_700_000_000_000,
    )
    context = CompleteInvoiceContext(
        invoice_id=invoice.id,
        completed_by=_user(),
        invoice=invoice,
    )

    step = CreateMixedReceiptsStep(FakeReceiptsRepo())
    assert step.should_execute(context) is True
    await step.execute(context)

    assert len(created_receipts) == 2
    assert all(r.branchId == "BR-0005" for r in created_receipts)

    recorded_calls: list[tuple[str, str | None]] = []

    class FakeInvoicesDataSource:
        async def get_invoices(self, **kwargs: Any) -> list[dict[str, Any]]:
            recorded_calls.append(("get_invoices", kwargs.get("branch_id")))
            return []

        async def get_totals(self, **kwargs: Any) -> InvoiceTotals:
            recorded_calls.append(("get_totals", kwargs.get("branch_id")))
            return InvoiceTotals()

        async def get_totals_by_payment_type(
            self, **kwargs: Any
        ) -> list[Any]:
            recorded_calls.append(
                ("get_totals_by_payment_type", kwargs.get("branch_id"))
            )
            return []

        async def get_product_sales(
            self, limit: int = 50, branch_id: str | None = None
        ) -> list[Any]:
            recorded_calls.append(("get_product_sales", branch_id))
            return []

        async def get_invoices_by_product(
            self,
            product_id: str,
            branch_id: str | None = None,
            limit: int | None = None,
            offset: int = 0,
        ) -> list[dict[str, Any]]:
            recorded_calls.append(("get_invoices_by_product", branch_id))
            return []

        async def get_product_sales_total(
            self, product_id: str, branch_id: str | None = None
        ) -> ProductSalesTotal:
            recorded_calls.append(("get_product_sales_total", branch_id))
            return ProductSalesTotal(productId=product_id)

        async def get_pending_invoices_by_client(
            self,
            client_id: str,
            branch_id: str | None = None,
            limit: int | None = None,
            offset: int = 0,
        ) -> list[dict[str, Any]]:
            recorded_calls.append(("get_pending_invoices_by_client", branch_id))
            return []

    inv_repo = InvoicesRepository(
        FakeInvoicesDataSource(),  # type: ignore[arg-type]
        clients_repo=SimpleNamespace(),  # type: ignore[arg-type]
        counters_repo=SimpleNamespace(),  # type: ignore[arg-type]
        app_settings_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )
    await inv_repo.get_invoices(branch_id="BR-0001")
    await inv_repo.get_totals(branch_id="BR-0001")
    await inv_repo.get_totals_by_payment_type(branch_id="BR-0001")
    await inv_repo.get_product_sales(branch_id="BR-0001")
    await inv_repo.get_invoices_by_product("PRD-1", branch_id="BR-0001")
    await inv_repo.get_product_sales_total("PRD-1", branch_id="BR-0001")
    await inv_repo.get_pending_invoices_by_client("CLI-1", branch_id="BR-0001")

    assert recorded_calls == [
        ("get_invoices", "BR-0001"),
        ("get_totals", "BR-0001"),
        ("get_totals_by_payment_type", "BR-0001"),
        ("get_product_sales", "BR-0001"),
        ("get_invoices_by_product", "BR-0001"),
        ("get_product_sales_total", "BR-0001"),
        ("get_pending_invoices_by_client", "BR-0001"),
    ]


@pytest.mark.asyncio
async def test_receipt_validates_branch_mismatch_and_filters() -> None:
    invoice = InvoiceInDb(
        id="INV-1",
        docNumber="FAC-000001",
        branchId="BR-0002",
        clientId="CLI-1",
        clientInfo=_client_info(),
        status="completed",
        financialStatus="pending",
        paymentType="credit",
        total=1000,
        amountPaid=0,
        createdBy=_user_info(),
        createdAt=1_700_000_000_000,
    )

    recorded_calls: list[tuple[str, str | None]] = []

    class FakeReceiptsDS:
        async def get_receipts(self, **kwargs: Any) -> list[dict[str, Any]]:
            recorded_calls.append(("get_receipts", kwargs.get("branch_id")))
            return []

        async def get_totals(self, **kwargs: Any) -> ReceiptTotals:
            recorded_calls.append(("get_totals", kwargs.get("branch_id")))
            return ReceiptTotals()

        async def get_totals_by_payment_method(
            self, **kwargs: Any
        ) -> list[Any]:
            recorded_calls.append(
                ("get_totals_by_payment_method", kwargs.get("branch_id"))
            )
            return []

    class FakeInvoicesRepo:
        async def get_invoice_by_id(
            self, invoice_id: str, session: Any = None
        ) -> InvoiceInDb | None:
            return invoice

    repo = ReceiptsRepository(
        FakeReceiptsDS(),  # type: ignore[arg-type]
        counters_repo=SimpleNamespace(),  # type: ignore[arg-type]
        clients_repo=SimpleNamespace(),  # type: ignore[arg-type]
        invoices_repo=FakeInvoicesRepo(),  # type: ignore[arg-type]
        app_settings_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )

    mismatch_create = CreateReceipt(
        branchId="BR-0001",
        clientId="CLI-1",
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="INV-1",
                docNumber="FAC-000001",
                amountApplied=500,
            )
        ],
        paymentMethod="cash",
        total=500,
    )

    with pytest.raises(BusinessRuleException) as exc_info:
        await repo.load_and_validate_invoices(mismatch_create)
    assert exc_info.value.code == "BRANCH_MISMATCH"

    matching_create = mismatch_create.model_copy(update={"branchId": "BR-0002"})
    loaded = await repo.load_and_validate_invoices(matching_create)
    assert len(loaded) == 1

    await repo.get_receipts(branch_id="BR-0002")
    await repo.get_totals(branch_id="BR-0002")
    await repo.get_totals_by_payment_method(branch_id="BR-0002")
    assert recorded_calls == [
        ("get_receipts", "BR-0002"),
        ("get_totals", "BR-0002"),
        ("get_totals_by_payment_method", "BR-0002"),
    ]


@pytest.mark.asyncio
async def test_devolution_validates_branch_mismatch_and_filters() -> None:
    invoice = InvoiceInDb(
        id="INV-1",
        docNumber="FAC-000001",
        branchId="BR-0002",
        clientId="CLI-1",
        clientInfo=_client_info(),
        status="completed",
        saleItems=[_sale_item()],
        total=1000,
        createdBy=_user_info(),
        createdAt=1_700_000_000_000,
    )

    created_docs: list[dict[str, Any]] = []
    recorded_calls: list[tuple[str, str | None]] = []

    class FakeDevolutionsDS:
        async def create_devolution(
            self, devolution: dict[str, Any], session: Any = None
        ) -> dict[str, Any]:
            created_docs.append(devolution)
            return devolution

        async def get_devolutions(self, **kwargs: Any) -> list[dict[str, Any]]:
            recorded_calls.append(("get_devolutions", kwargs.get("branch_id")))
            return []

    class FakeCountersRepo:
        async def increment_counter(
            self, _key: str, _session: Any = None
        ) -> Any:
            return SimpleNamespace(value=1)

    class FakeAppSettingsRepo:
        async def get_or_create_settings(self) -> AppSettingInDb:
            return AppSettingInDb(
                id="APP_SETTINGS",
                createdAt=1_700_000_000_000,
            )

    class FakeClientsRepo:
        async def get_client_by_id(self, client_id: str) -> Any:
            return SimpleNamespace(
                id=client_id,
                fullName="Ana Perez",
                phone="5551234",
                email="ana@example.com",
            )

    class FakeInvoicesRepo:
        clients_repo = FakeClientsRepo()

        async def get_invoice_by_id(
            self, invoice_id: str, session: Any = None
        ) -> InvoiceInDb | None:
            return invoice

    repo = DevolutionsRepository(
        FakeDevolutionsDS(),  # type: ignore[arg-type]
        invoices_repo=FakeInvoicesRepo(),  # type: ignore[arg-type]
        products_repo=SimpleNamespace(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepo(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepo(),  # type: ignore[arg-type]
    )

    mismatch_create = CreateDevolution(
        branchId="BR-0001",
        clientId="CLI-1",
        originalInvoiceId="INV-1",
        returnedItems=[_sale_item()],
    )
    with pytest.raises(BusinessRuleException) as exc_info:
        await repo.create_devolution(mismatch_create, _user())
    assert exc_info.value.code == "BRANCH_MISMATCH"

    matching_create = mismatch_create.model_copy(update={"branchId": "BR-0002"})
    devolution = await repo.create_devolution(matching_create, _user())
    assert devolution.branchId == "BR-0002"
    assert created_docs[0]["branchId"] == "BR-0002"

    # Pipeline complete step also validates branch match
    mismatched_devolution = devolution.model_copy(update={"branchId": "BR-0009"})
    step = LoadOriginalInvoiceAndPriorDevolutionsStep(
        FakeInvoicesRepo(), repo
    )
    ctx = CompleteDevolutionContext(
        devolution_id=devolution.id,
        completed_by=_user(),
        devolution=mismatched_devolution,
    )
    with pytest.raises(BusinessRuleException) as step_exc:
        await step.execute(ctx)
    assert step_exc.value.code == "BRANCH_MISMATCH"

    await repo.get_devolutions(branch_id="BR-0002")
    assert recorded_calls == [("get_devolutions", "BR-0002")]


@pytest.mark.asyncio
async def test_cash_movement_branch_id_propagation_and_filters() -> None:
    created_docs: list[dict[str, Any]] = []
    recorded_calls: list[tuple[str, str | None]] = []

    class FakeCashMovementsDS:
        async def create_cash_movement(
            self, cash_movement: dict[str, Any], session: Any = None
        ) -> dict[str, Any]:
            created_docs.append(cash_movement)
            return cash_movement

        async def get_cash_movements(
            self, **kwargs: Any
        ) -> list[dict[str, Any]]:
            recorded_calls.append(
                ("get_cash_movements", kwargs.get("branch_id"))
            )
            return []

        async def get_totals(self, **kwargs: Any) -> CashMovementTotals:
            recorded_calls.append(("get_totals", kwargs.get("branch_id")))
            return CashMovementTotals()

    class FakeCountersRepo:
        async def increment_counter(
            self, _key: str, _session: Any = None
        ) -> Any:
            return SimpleNamespace(value=1)

    class FakeAppSettingsRepo:
        async def get_or_create_settings(self) -> AppSettingInDb:
            return AppSettingInDb(
                id="APP_SETTINGS",
                enableBillingModule=True,
                createdAt=1_700_000_000_000,
            )

    repo = CashMovementsRepository(
        FakeCashMovementsDS(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepo(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepo(),  # type: ignore[arg-type]
    )

    movement = await repo.create_cash_movement(
        CreateCashMovement(
            branchId="BR-0004",
            type="in",
            amount=1500,
            reason="Fondo inicial",
        ),
        _user(),
    )
    assert movement.branchId == "BR-0004"
    assert created_docs[0]["branchId"] == "BR-0004"

    await repo.get_cash_movements(branch_id="BR-0004")
    await repo.get_totals(branch_id="BR-0004")
    assert recorded_calls == [
        ("get_cash_movements", "BR-0004"),
        ("get_totals", "BR-0004"),
    ]
