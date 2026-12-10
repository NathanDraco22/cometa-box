from contextlib import asynccontextmanager
from copy import deepcopy
from typing import Any, Self

import pytest

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.invoices import (
    cancel_invoice,
    complete_invoice,
    create_invoice,
)
from appointment_business.core.invoices.pipeline.build_pipeline import (
    build_cancel_invoice_pipeline,
    build_complete_invoice_pipeline,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CreateCashMovement,
)
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    MixedPaymentPart,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.invoices import CreateInvoice, InvoiceInDb
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementInDb,
)
from appointment_business.repos.v1.products import (
    ProductAccount,
    ProductInDb,
    QuantityAttempt,
    UpdateProduct,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
    ReceiptInDb,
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


def _client_info() -> ClientInfo:
    return ClientInfo(id="C1", fullName="Ana Pérez", phone="88888888")


def _product_item(product_type: str = "item") -> ProductItem:
    return ProductItem(
        id="P1",
        name="Crema Facial",
        code="CR-1",
        productType=product_type,
    )


def _sale_item(
    quantity: int = 1,
    price: int = 10000,
    cost: int = 200,
    product_type: str = "item",
) -> SaleItem:
    return SaleItem(
        product=_product_item(product_type),
        quantity=quantity,
        cost=cost,
        price=price,
    )


def _part(method: str, amount: int) -> MixedPaymentPart:
    return MixedPaymentPart(method=method, amount=amount)  # type: ignore[arg-type]


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "taxRate": 0,
        "enableProductsModule": True,
        "enableBillingModule": True,
        "useMixedPayments": True,
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _invoice(
    invoice_id: str = "I1",
    *,
    status: str = "draft",
    payment_type: str = "cash",
    items: list[SaleItem] | None = None,
    mixed_payments: list[MixedPaymentPart] | None = None,
    appointment_id: str | None = None,
    bank_reference: str = "",
    total: int = 0,
    amount_paid: int = 0,
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber="FAC-000001",
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        appointmentId=appointment_id,
        saleItems=items or [],
        status=status,  # type: ignore[arg-type]
        paymentType=payment_type,  # type: ignore[arg-type]
        bankReference=bank_reference,
        mixedPayments=mixed_payments or [],
        total=total,
        amountPaid=amount_paid,
        createdAt=1,
    )


def _product(
    quantity: int = 10,
    product_type: str = "item",
) -> ProductInDb:
    return ProductInDb(
        id="P1",
        name="Crema Facial",
        productType=product_type,  # type: ignore[arg-type]
        account=ProductAccount(
            quantity=quantity,
            cost=200,
            price1=10000,
        ),
        createdAt=1,
    )


def _receipt(
    receipt_id: str = "R1",
    *,
    invoice_id: str = "I1",
    total: int = 1000,
    payment_method: str = "cash",
    is_mixed: bool = False,
) -> ReceiptInDb:
    return ReceiptInDb(
        id=receipt_id,
        docNumber=f"REC-{receipt_id}",
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="U1", username="user-U1", fullName="User U1"),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId=invoice_id,
                docNumber="FAC-000001",
                amountApplied=total,
            )
        ],
        paymentMethod=payment_method,  # type: ignore[arg-type]
        total=total,
        isMixedPayment=is_mixed,
        createdAt=1,
    )


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb) -> None:
        self.settings = settings

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings

    async def get_settings(self) -> AppSettingInDb:
        return self.settings


class FakeInvoicesRepository:
    def __init__(self, invoices: list[InvoiceInDb] | None = None) -> None:
        self.invoices: dict[str, InvoiceInDb] = {
            invoice.id: invoice for invoice in invoices or []
        }
        self.created: list[CreateInvoice] = []
        self.updates: list[dict[str, Any]] = []
        self._sequence = 0

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        return self.invoices.get(invoice_id)

    async def create_invoice(
        self,
        create: CreateInvoice,
        created_by: UserInDb,
        session: Any = None,
    ) -> InvoiceInDb:
        self.created.append(create)
        self._sequence += 1
        invoice = InvoiceInDb(
            id=f"NEW-{self._sequence}",
            docNumber=f"FAC-{self._sequence:06d}",
            clientId=create.clientId,
            clientInfo=_client_info(),
            createdBy=UserInfo(
                id=created_by.id,
                username=created_by.username,
                fullName=created_by.fullName,
            ),
            appointmentId=create.appointmentId,
            saleItems=deepcopy(create.saleItems),
            description=create.description,
            status="draft",
            paymentType=create.paymentType,
            bankReference=create.bankReference,
            paymentDetail=create.paymentDetail,
            mixedPayments=deepcopy(create.mixedPayments),
            discountType=create.discountType,
            discountValue=create.discountValue,
            total=sum(item.quantity * item.price for item in create.saleItems),
            createdAt=1,
        )
        self.invoices[invoice.id] = invoice
        return invoice

    async def update_invoice_fields(
        self,
        invoice_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceInDb | None:
        invoice = self.invoices.get(invoice_id)
        if invoice is None:
            return None

        self.updates.append(deepcopy(fields))
        updated = InvoiceInDb.model_validate(
            {**invoice.model_dump(), **deepcopy(fields)}
        )
        self.invoices[invoice_id] = updated
        return updated


class FakeProductsRepository:
    def __init__(self, products: list[ProductInDb] | None = None) -> None:
        self.products: dict[str, ProductInDb] = {
            product.id: product for product in products or []
        }
        self.loaded: list[str] = []
        self.updates: list[tuple[str, UpdateProduct]] = []
        self.quantity_attempts_calls: list[list[QuantityAttempt]] = []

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
        attempts: list[QuantityAttempt],
        branch_id: str,
        updated_at: int | None = None,
        session: Any = None,
    ) -> None:
        self.quantity_attempts_calls.append(list(attempts))
        for attempt in attempts:
            product = self.products.get(attempt.productId)
            if product is None or product.productType != "item":
                continue
            account = product.account.model_copy(
                update={"quantity": product.account.quantity + attempt.delta}
            )
            self.products[attempt.productId] = product.model_copy(
                update={"account": account}
            )


class FakeProductMovementsRepository:
    def __init__(self) -> None:
        self.batches: list[list[CreateProductMovement]] = []
        self.created: list[ProductMovementInDb] = []

    async def create_movements_batch(
        self,
        creates: list[CreateProductMovement],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[ProductMovementInDb]:
        self.batches.append(list(creates))
        now = created_at or 1
        items = [
            ProductMovementInDb(
                id=f"PM-{len(self.created) + idx + 1}",
                createdAt=now,
                **create.model_dump(),
            )
            for idx, create in enumerate(creates)
        ]
        self.created.extend(items)
        return items


class FakeReceiptsRepository:
    def __init__(self, receipts: list[ReceiptInDb] | None = None) -> None:
        self.created: list[CreateReceipt] = []
        self.receipts = list(receipts or [])
        self.reverted_ids: list[str] = []
        self.cancelled_ids: list[str] = []

    async def create_receipt(
        self,
        create: CreateReceipt,
        created_by: UserInDb,
        session: Any = None,
        **kwargs: Any,
    ) -> ReceiptInDb:
        self.created.append(create)
        return ReceiptInDb(
            id=f"R{len(self.created)}",
            docNumber=f"REC-{len(self.created):06d}",
            createdBy=UserInfo(
                id=created_by.id,
                username=created_by.username,
                fullName=created_by.fullName,
            ),
            createdAt=1,
            **create.model_dump(),
        )

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[ReceiptInDb]:
        return [
            receipt
            for receipt in self.receipts
            if not receipt.isDeleted
            and any(
                applied.invoiceId == invoice_id
                for applied in receipt.appliedInvoices
            )
        ]

    async def revert_invoice_payments(
        self, receipt: ReceiptInDb, session: Any = None
    ) -> None:
        self.reverted_ids.append(receipt.id)

    async def mark_receipt_cancelled(
        self,
        receipt_id: str,
        cancelled_by: UserInDb,
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> ReceiptInDb:
        self.cancelled_ids.append(receipt_id)
        receipt = next(
            item for item in self.receipts if item.id == receipt_id
        )
        cancelled = receipt.model_copy(
            update={
                "isDeleted": True,
                "cancelledAt": 1,
                "cancellationReason": reason,
            }
        )
        self.receipts = [
            cancelled if item.id == receipt_id else item
            for item in self.receipts
        ]
        return cancelled


class FakeCashMovementsRepository:
    def __init__(self) -> None:
        self.created: list[CreateCashMovement] = []

    async def create_cash_movement(
        self,
        create: CreateCashMovement,
        created_by: UserInDb,
        session: Any = None,
    ) -> CashMovementInDb:
        self.created.append(create)
        return CashMovementInDb(
            id=f"MOV-{len(self.created)}",
            docNumber=f"MOV-{len(self.created):06d}",
            createdBy=UserInfo(
                id=created_by.id,
                username=created_by.username,
                fullName=created_by.fullName,
            ),
            createdAt=1,
            **create.model_dump(),
        )


class FakeAppointmentsRepository:
    def __init__(self) -> None:
        self.updates: list[tuple[str, dict[str, Any]]] = []

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: Any,
        session: Any = None,
    ) -> None:
        self.updates.append(
            (appointment_id, appointment.model_dump(exclude_unset=True))
        )


def _repositories(
    invoice: InvoiceInDb,
    *,
    settings: AppSettingInDb | None = None,
    products: list[ProductInDb] | None = None,
    receipts: list[ReceiptInDb] | None = None,
) -> tuple[
    FakeInvoicesRepository,
    FakeAppSettingsRepository,
    FakeProductsRepository,
    FakeReceiptsRepository,
    FakeAppointmentsRepository,
    FakeProductMovementsRepository,
    FakeCashMovementsRepository,
]:
    return (
        FakeInvoicesRepository([invoice]),
        FakeAppSettingsRepository(settings or _settings()),
        FakeProductsRepository(products or [_product()]),
        FakeReceiptsRepository(receipts),
        FakeAppointmentsRepository(),
        FakeProductMovementsRepository(),
        FakeCashMovementsRepository(),
    )


async def _complete(
    invoice: InvoiceInDb,
    *,
    settings: AppSettingInDb | None = None,
    products: list[ProductInDb] | None = None,
) -> tuple[
    InvoiceInDb,
    FakeInvoicesRepository,
    FakeProductsRepository,
    FakeReceiptsRepository,
    FakeAppointmentsRepository,
    FakeProductMovementsRepository,
]:
    (
        invoices_repo,
        settings_repo,
        products_repo,
        receipts_repo,
        appts_repo,
        movements_repo,
        _,
    ) = _repositories(invoice, settings=settings, products=products)
    pipeline = build_complete_invoice_pipeline(
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        appointments_repo=appts_repo,  # type: ignore[arg-type]
        product_movements_repo=movements_repo,  # type: ignore[arg-type]
    )
    result = await complete_invoice(
        invoice.id,
        _user(),
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )
    return (
        result,
        invoices_repo,
        products_repo,
        receipts_repo,
        appts_repo,
        movements_repo,
    )


async def _cancel(
    invoice: InvoiceInDb,
    *,
    reason: str | None = "Cliente desistió",
    products: list[ProductInDb] | None = None,
    receipts: list[ReceiptInDb] | None = None,
) -> tuple[
    InvoiceInDb,
    FakeInvoicesRepository,
    FakeProductsRepository,
    FakeReceiptsRepository,
    FakeAppointmentsRepository,
    FakeProductMovementsRepository,
    FakeCashMovementsRepository,
]:
    (
        invoices_repo,
        _,
        products_repo,
        receipts_repo,
        appts_repo,
        movements_repo,
        cash_repo,
    ) = _repositories(invoice, products=products, receipts=receipts)
    pipeline = build_cancel_invoice_pipeline(
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        appointments_repo=appts_repo,  # type: ignore[arg-type]
        product_movements_repo=movements_repo,  # type: ignore[arg-type]
        cash_movements_repo=cash_repo,  # type: ignore[arg-type]
    )
    result = await cancel_invoice(
        invoice.id,
        _user("U-CANCEL"),
        reason,
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )
    return (
        result,
        invoices_repo,
        products_repo,
        receipts_repo,
        appts_repo,
        movements_repo,
        cash_repo,
    )


@pytest.mark.asyncio
async def test_complete_cash_invoice_deducts_stock_and_links_appointment() -> None:
    invoice = _invoice(
        items=[_sale_item(quantity=2, price=1000, cost=200)],
        appointment_id="A1",
    )

    result, _, products_repo, receipts_repo, appts_repo, movements_repo = (
        await _complete(invoice, products=[_product(quantity=10)])
    )

    assert result.status == "completed"
    assert result.financialStatus == "paid"
    assert result.total == 2000
    assert result.amountPaid == 2000
    assert result.paidAt is not None
    assert result.completedAt is not None
    assert result.completedBy is not None
    assert result.completedBy.id == "U1"
    assert products_repo.loaded == []
    assert products_repo.quantity_attempts_calls == [
        [QuantityAttempt(productId="P1", delta=-2)]
    ]
    assert products_repo.products["P1"].account.quantity == 8
    assert len(movements_repo.batches) == 1
    assert len(movements_repo.created) == 1
    movement = movements_repo.created[0]
    assert movement.type == "out"
    assert movement.subType == "invoice"
    assert movement.documentId == "FAC-000001"
    assert movement.productId == "P1"
    assert movement.quantity == 2
    assert receipts_repo.created == []
    assert appts_repo.updates == [("A1", {"invoiceId": "I1"})]


@pytest.mark.asyncio
async def test_complete_mixed_invoice_creates_receipts_and_normalizes_parts() -> None:
    invoice = _invoice(
        payment_type="mixed",
        items=[_sale_item(quantity=1, price=10000, product_type="service")],
        mixed_payments=[_part("cash", 7000), _part("card", 5000)],
    )

    result, _, _, receipts_repo, _, _ = await _complete(invoice)

    assert result.status == "completed"
    assert result.financialStatus == "paid"
    assert result.total == 10000
    assert result.amountPaid == 10000
    assert [part.amount for part in result.mixedPayments] == [5000, 5000]
    assert len(receipts_repo.created) == 2
    assert [receipt.total for receipt in receipts_repo.created] == [5000, 5000]
    assert [receipt.paymentMethod for receipt in receipts_repo.created] == [
        "cash",
        "card",
    ]
    assert all(
        receipt.isMixedPayment for receipt in receipts_repo.created
    )
    assert [
        receipt.appliedInvoices[0].amountApplied
        for receipt in receipts_repo.created
    ] == [5000, 5000]


@pytest.mark.asyncio
async def test_complete_service_invoice_does_not_touch_stock() -> None:
    invoice = _invoice(
        items=[_sale_item(quantity=1, price=5000, product_type="service")]
    )

    result, _, products_repo, _, _, movements_repo = await _complete(invoice)

    assert result.status == "completed"
    assert result.amountPaid == 5000
    assert products_repo.loaded == []
    assert products_repo.updates == []
    assert products_repo.quantity_attempts_calls == []
    assert movements_repo.batches == []


@pytest.mark.asyncio
async def test_complete_invoice_trusts_frontend_without_find_one_or_stock_errors() -> (
    None
):
    invoice = _invoice(items=[_sale_item(quantity=3, price=1000)])

    result, _, products_repo, _, _, movements_repo = await _complete(
        invoice, products=[_product(quantity=2)]
    )

    assert result.status == "completed"
    assert products_repo.loaded == []
    assert products_repo.products["P1"].account.quantity == -1
    assert len(movements_repo.created) == 1
    assert movements_repo.created[0].subType == "invoice"


@pytest.mark.asyncio
async def test_complete_invoice_with_billing_disabled_is_denied() -> None:
    invoice = _invoice(items=[_sale_item()])

    with pytest.raises(BusinessRuleException) as error:
        await _complete(
            invoice, settings=_settings(enableBillingModule=False)
        )

    assert error.value.code == "BILLING_MODULE_DISABLED"


@pytest.mark.asyncio
async def test_complete_non_draft_invoice_is_denied() -> None:
    invoice = _invoice(status="completed", items=[_sale_item()])

    with pytest.raises(BusinessRuleException) as error:
        await _complete(invoice)

    assert error.value.code == "INVOICE_NOT_DRAFT"


@pytest.mark.asyncio
async def test_complete_card_invoice_without_bank_reference_is_denied() -> None:
    invoice = _invoice(
        payment_type="card",
        bank_reference="",
        items=[_sale_item(product_type="service")],
    )

    with pytest.raises(BusinessRuleException) as error:
        await _complete(invoice)

    assert error.value.code == "INVOICE_PAYMENT_INVALID"


@pytest.mark.asyncio
async def test_cancel_completed_invoice_restores_stock_and_receipts() -> None:
    invoice = _invoice(
        status="completed",
        items=[_sale_item(quantity=2, price=1000)],
        appointment_id="A1",
        total=2000,
    )

    result, _, products_repo, receipts_repo, appts_repo, movements_repo, cash_repo = (
        await _cancel(invoice, products=[_product(quantity=3)])
    )

    assert result.status == "cancelled"
    assert result.cancelledAt is not None
    assert result.cancelledBy is not None
    assert result.cancelledBy.id == "U-CANCEL"
    assert result.cancellationReason == "Cliente desistió"
    assert result.amountPaid == 0
    assert result.financialStatus == "pending"
    assert products_repo.loaded == []
    assert products_repo.quantity_attempts_calls == [
        [QuantityAttempt(productId="P1", delta=2)]
    ]
    assert products_repo.products["P1"].account.quantity == 5
    assert len(movements_repo.batches) == 1
    assert len(movements_repo.created) == 1
    movement = movements_repo.created[0]
    assert movement.type == "in"
    assert movement.subType == "invoice_cancellation"
    assert movement.documentId == "FAC-000001"
    assert movement.productId == "P1"
    assert movement.quantity == 2
    assert receipts_repo.cancelled_ids == []
    assert cash_repo.created == []
    assert appts_repo.updates == [("A1", {"invoiceId": None})]


@pytest.mark.asyncio
async def test_cancel_draft_invoice_skips_stock_and_receipts() -> None:
    invoice = _invoice(items=[_sale_item(quantity=2)])

    result, _, products_repo, receipts_repo, appts_repo, movements_repo, cash_repo = (
        await _cancel(invoice)
    )

    assert result.status == "cancelled"
    assert products_repo.loaded == []
    assert products_repo.quantity_attempts_calls == []
    assert movements_repo.batches == []
    assert receipts_repo.cancelled_ids == []
    assert cash_repo.created == []
    assert appts_repo.updates == []


@pytest.mark.asyncio
async def test_cancel_invoice_cancels_cash_receipt_and_creates_cash_out() -> None:
    invoice = _invoice(
        status="completed",
        payment_type="credit",
        items=[_sale_item(product_type="service")],
        total=2000,
        amount_paid=1000,
    )

    result, _, _, receipts_repo, _, _, cash_repo = await _cancel(
        invoice, receipts=[_receipt(total=1000, payment_method="cash")]
    )

    assert result.status == "cancelled"
    assert result.amountPaid == 0
    assert receipts_repo.reverted_ids == ["R1"]
    assert receipts_repo.cancelled_ids == ["R1"]
    assert len(cash_repo.created) == 1
    refund = cash_repo.created[0]
    assert refund.type == "out"
    assert refund.amount == 1000
    assert refund.branchId == "ORIGIN_BRANCH"
    assert "Anulación de factura FAC-000001" in refund.reason


@pytest.mark.asyncio
async def test_cancel_invoice_with_card_receipt_does_not_create_cash_out() -> None:
    invoice = _invoice(
        status="completed",
        payment_type="credit",
        items=[_sale_item(product_type="service")],
        total=2000,
        amount_paid=1000,
    )

    result, _, _, receipts_repo, _, _, cash_repo = await _cancel(
        invoice,
        receipts=[_receipt(total=1000, payment_method="card")],
    )

    assert result.status == "cancelled"
    assert result.amountPaid == 0
    assert receipts_repo.reverted_ids == ["R1"]
    assert receipts_repo.cancelled_ids == ["R1"]
    assert cash_repo.created == []


@pytest.mark.asyncio
async def test_cancel_invoice_with_mixed_cash_receipt_skips_revert() -> None:
    invoice = _invoice(
        status="completed",
        payment_type="mixed",
        items=[_sale_item(product_type="service")],
        total=2000,
        amount_paid=2000,
    )

    _, _, _, receipts_repo, _, _, cash_repo = await _cancel(
        invoice,
        receipts=[
            _receipt(total=2000, payment_method="cash", is_mixed=True)
        ],
    )

    assert receipts_repo.reverted_ids == []
    assert receipts_repo.cancelled_ids == ["R1"]
    assert len(cash_repo.created) == 1
    assert cash_repo.created[0].amount == 2000


@pytest.mark.asyncio
async def test_cancel_fully_paid_cash_invoice_without_receipts_refunds_paid_amount() -> (
    None
):
    invoice = _invoice(
        status="completed",
        payment_type="cash",
        items=[_sale_item(product_type="service")],
        total=2000,
        amount_paid=2000,
    )

    _, _, _, _, _, _, cash_repo = await _cancel(invoice)

    assert len(cash_repo.created) == 1
    assert cash_repo.created[0].type == "out"
    assert cash_repo.created[0].amount == 2000


@pytest.mark.asyncio
async def test_create_invoice_draft_does_not_complete() -> None:
    invoices_repo = FakeInvoicesRepository()
    create = CreateInvoice(
        clientId="C1",
        saleItems=[_sale_item(quantity=1, price=1000)],
    )

    result = await create_invoice(
        create, _user(), invoices_repo=invoices_repo  # type: ignore[arg-type]
    )

    assert result.status == "draft"
    assert len(invoices_repo.created) == 1
    assert invoices_repo.updates == []


@pytest.mark.asyncio
async def test_create_invoice_with_completed_status_runs_pipeline() -> None:
    invoices_repo = FakeInvoicesRepository()
    settings_repo = FakeAppSettingsRepository(_settings())
    products_repo = FakeProductsRepository([_product(quantity=10)])
    receipts_repo = FakeReceiptsRepository()
    appts_repo = FakeAppointmentsRepository()
    movements_repo = FakeProductMovementsRepository()
    pipeline = build_complete_invoice_pipeline(
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        appointments_repo=appts_repo,  # type: ignore[arg-type]
        product_movements_repo=movements_repo,  # type: ignore[arg-type]
    )
    create = CreateInvoice(
        clientId="C1",
        status="completed",
        saleItems=[_sale_item(quantity=1, price=1000)],
    )

    result = await create_invoice(
        create,
        _user(),
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        pipeline=pipeline,
        session_factory=fake_session_factory,
    )

    assert len(invoices_repo.created) == 1
    assert invoices_repo.created[0].status == "completed"
    assert result.status == "completed"
    assert result.total == 1000
    assert products_repo.products["P1"].account.quantity == 9
