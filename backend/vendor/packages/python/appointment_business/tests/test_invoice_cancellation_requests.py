from contextlib import asynccontextmanager
from typing import Any, Self

import pytest

from appointment_business.core.cancellations.approve_invoice_cancellation import (
    approve_invoice_cancellation,
)
from appointment_business.core.cancellations.cancel_invoice_cancellation import (
    cancel_invoice_cancellation,
)
from appointment_business.core.cancellations.create_invoice_cancellation import (
    create_invoice_cancellation,
)
from appointment_business.core.cancellations.reject_invoice_cancellation import (
    reject_invoice_cancellation,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.invoices.pipeline.build_pipeline import (
    build_cancel_invoice_pipeline,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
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
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.invoice_cancellation_requests import (
    ApproveCancellationRequestBody,
    CreateInvoiceCancellationRequest,
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementInDb,
)
from appointment_business.repos.v1.products import QuantityAttempt
from appointment_business.repos.v1.receipts import AppliedInvoice, ReceiptInDb
from appointment_business.repos.v1.users import UserInDb


def _user(user_id: str = "u-1", role: str = "staff") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=100 if role == "admin" else 10,
        createdAt=1_700_000_000_000,
    )


def _client_info() -> ClientInfo:
    return ClientInfo(
        id="c-1",
        fullName="Juan Pérez",
        phone="88887777",
        email="juan@example.com",
    )


def _invoice(
    invoice_id: str = "inv-1",
    *,
    branch_id: str = "BR-001",
    status: str = "completed",
    payment_type: str = "cash",
    appointment_id: str | None = "appt-1",
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber="FAC-000001",
        branchId=branch_id,
        clientId="c-1",
        appointmentId=appointment_id,
        clientInfo=_client_info(),
        createdBy=UserInfo(id="u-1", username="user-u-1", fullName="User u-1"),
        status=status,  # type: ignore[arg-type]
        financialStatus="paid",
        paymentType=payment_type,  # type: ignore[arg-type]
        total=15000,
        amountPaid=15000,
        saleItems=[
            SaleItem(
                product=ProductItem(
                    id="prod-1",
                    name="Shampoo",
                    productType="item",
                ),
                quantity=2,
                cost=2500,
                price=5000,
                subTotal=10000,
                total=10000,
            ),
            SaleItem(
                product=ProductItem(
                    id="prod-2",
                    name="Corte",
                    productType="service",
                ),
                quantity=1,
                cost=0,
                price=5000,
                subTotal=5000,
                total=5000,
            ),
        ],
        createdAt=1_700_000_000_000,
    )


def _receipt(
    receipt_id: str = "rec-1",
    *,
    is_mixed: bool = False,
    is_deleted: bool = False,
) -> ReceiptInDb:
    return ReceiptInDb(
        id=receipt_id,
        docNumber="REC-000001",
        branchId="BR-001",
        clientId="c-1",
        clientInfo=_client_info(),
        createdBy=UserInfo(id="u-1", username="user-u-1", fullName="User u-1"),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="inv-1",
                docNumber="FAC-000001",
                amountApplied=5000,
            )
        ],
        paymentMethod="cash",
        total=5000,
        isMixedPayment=is_mixed,
        isDeleted=is_deleted,
        createdAt=1_700_000_000_000,
    )


class FakeCountersRepository:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}

    async def increment_counter(
        self, counter_key: str, session: Any = None
    ) -> Any:
        from types import SimpleNamespace

        self.values[counter_key] = self.values.get(counter_key, 0) + 1
        return SimpleNamespace(value=self.values[counter_key])


class FakeAppSettingsRepository:
    def __init__(self, *, use_invoice_cancellations: bool = True) -> None:
        self.settings = AppSettingInDb(
            createdAt=1_700_000_000_000,
            useInvoiceCancellations=use_invoice_cancellations,
        )

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


class FakeInvoiceCancellationRequestsDataSource:
    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}

    async def create_invoice_cancellation_request(
        self, invoice_cancellation_request: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.docs[invoice_cancellation_request["id"]] = dict(
            invoice_cancellation_request
        )
        return invoice_cancellation_request

    async def has_pending_for_invoice(
        self, invoice_id: str, session: Any = None
    ) -> bool:
        return any(
            doc.get("invoiceId") == invoice_id
            and doc.get("status") == "pending"
            and not doc.get("isDeleted", False)
            for doc in self.docs.values()
        )

    async def get_invoice_cancellation_request_by_id(
        self, request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        doc = self.docs.get(request_id)
        if doc is None or doc.get("isDeleted", False):
            return None
        return dict(doc)

    async def update_invoice_cancellation_request_by_id(
        self, request_id: str, fields: dict[str, Any], session: Any = None
    ) -> dict[str, Any] | None:
        doc = self.docs.get(request_id)
        if doc is None or doc.get("isDeleted", False):
            return None
        doc.update(fields)
        return dict(doc)

    async def get_invoice_cancellation_requests(
        self, **_: Any
    ) -> list[dict[str, Any]]:
        return [
            dict(doc)
            for doc in self.docs.values()
            if not doc.get("isDeleted", False)
        ]

    async def count_pending(self, branch_id: str | None = None) -> int:
        return sum(
            1
            for doc in self.docs.values()
            if doc.get("status") == "pending"
            and not doc.get("isDeleted", False)
            and (branch_id is None or doc.get("branchId") == branch_id)
        )


class FakeInvoicesRepository:
    def __init__(self, invoices: dict[str, InvoiceInDb]) -> None:
        self.invoices = invoices

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        return self.invoices.get(invoice_id)

    async def update_invoice_fields(
        self,
        invoice_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceInDb | None:
        invoice = self.invoices.get(invoice_id)
        if invoice is None:
            return None
        data = invoice.model_dump()
        data.update(fields)
        updated = InvoiceInDb.model_validate(data)
        self.invoices[invoice_id] = updated
        return updated


class FakeProductsRepository:
    def __init__(self) -> None:
        self.attempts_calls: list[list[QuantityAttempt]] = []

    async def apply_quantity_attempts(
        self,
        attempts: list[QuantityAttempt],
        branch_id: str,
        *,
        updated_at: int,
        session: Any = None,
    ) -> None:
        self.attempts_calls.append(attempts)


class FakeProductMovementsRepository:
    def __init__(self) -> None:
        self.created_batches: list[list[CreateProductMovement]] = []

    async def create_movements_batch(
        self,
        movements: list[CreateProductMovement],
        *,
        session: Any = None,
        created_at: int | None = None,
    ) -> list[ProductMovementInDb]:
        self.created_batches.append(movements)
        return []


class FakeReceiptsRepository:
    def __init__(self, receipts: list[ReceiptInDb] | None = None) -> None:
        self.receipts = receipts or []
        self.reverted_ids: list[str] = []
        self.cancelled_ids: list[str] = []

    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[ReceiptInDb]:
        return [
            r
            for r in self.receipts
            if not r.isDeleted
            and any(a.invoiceId == invoice_id for a in r.appliedInvoices)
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
        receipt = next(r for r in self.receipts if r.id == receipt_id)
        return receipt.model_copy(
            update={"isDeleted": True, "cancelledAt": 1}
        )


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
        self.unlinked_calls: list[str] = []

    async def unlink_invoice(
        self, invoice_id: str, session: Any = None
    ) -> None:
        self.unlinked_calls.append(invoice_id)

    async def update_appointment_by_id(
        self, appointment_id: str, update: Any, session: Any = None
    ) -> None:
        self.unlinked_calls.append(appointment_id)


class FakeNotifier:
    def __init__(self) -> None:
        self.notified: list[InvoiceCancellationRequestInDb] = []

    async def notify_invoice_cancellation(
        self, request_doc: InvoiceCancellationRequestInDb
    ) -> None:
        self.notified.append(request_doc)


class FakeSession:
    def __init__(self) -> None:
        self.committed = False

    async def start_transaction(self) -> "FakeTransaction":
        return FakeTransaction(self)


class FakeTransaction:
    def __init__(self, session: FakeSession) -> None:
        self.session = session

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: object,
    ) -> bool:
        if exc_type is None:
            self.session.committed = True
        return False


def _make_session_factory(sessions: list[FakeSession]):
    @asynccontextmanager
    async def _factory():
        session = FakeSession()
        sessions.append(session)
        yield session

    return _factory


def test_policy_can_create_invoice_request() -> None:
    assert (
        CancellationRequestPolicy.can_create_invoice_request(
            enabled=False,
            invoice_status="completed",
            has_pending_request=False,
            has_active_receipts=False,
        ).code
        == "INVOICE_CANCELLATIONS_DISABLED"
    )
    assert (
        CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="draft",
            has_pending_request=False,
            has_active_receipts=False,
        ).code
        == "INVOICE_NOT_COMPLETED"
    )
    assert (
        CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="completed",
            has_pending_request=True,
            has_active_receipts=False,
        ).code
        == "CANCELLATION_REQUEST_ALREADY_PENDING"
    )
    assert (
        CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="completed",
            has_pending_request=False,
            has_active_receipts=True,
        ).code
        == "INVOICE_HAS_ACTIVE_RECEIPTS"
    )
    assert CancellationRequestPolicy.can_create_invoice_request(
        enabled=True,
        invoice_status="completed",
        has_pending_request=False,
        has_active_receipts=False,
    ).allowed


@pytest.mark.asyncio
async def test_create_invoice_cancellation_success_and_validations() -> None:
    staff = _user("u-staff", "staff")
    invoice = _invoice("inv-1", branch_id="BR-002", status="completed")
    invoices_repo = FakeInvoicesRepository({"inv-1": invoice})
    receipts_repo = FakeReceiptsRepository(
        [_receipt("rec-mix", is_mixed=True)]
    )
    settings_repo = FakeAppSettingsRepository(use_invoice_cancellations=True)
    requests_ds = FakeInvoiceCancellationRequestsDataSource()
    requests_repo = InvoiceCancellationRequestsRepository(
        requests_ds, counters_repo=FakeCountersRepository()  # type: ignore[arg-type]
    )

    created = await create_invoice_cancellation(
        CreateInvoiceCancellationRequest(
            invoiceId="inv-1", reason="Error en monto"
        ),
        staff,
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        app_settings_repo=settings_repo,  # type: ignore[arg-type]
        requests_repo=requests_repo,
    )

    assert created.docNumber == "ANF-000001"
    assert created.branchId == "BR-002"
    assert created.status == "pending"
    assert created.invoiceDocNumber == "FAC-000001"
    assert created.requestedBy.id == "u-staff"

    # Second pending request for same invoice must fail
    with pytest.raises(BusinessRuleException) as exc_info:
        await create_invoice_cancellation(
            CreateInvoiceCancellationRequest(
                invoiceId="inv-1", reason="Duplicada"
            ),
            staff,
            invoices_repo=invoices_repo,  # type: ignore[arg-type]
            receipts_repo=receipts_repo,  # type: ignore[arg-type]
            app_settings_repo=settings_repo,  # type: ignore[arg-type]
            requests_repo=requests_repo,
        )
    assert exc_info.value.code == "CANCELLATION_REQUEST_ALREADY_PENDING"


@pytest.mark.asyncio
async def test_create_invoice_cancellation_blocks_active_non_mixed_receipt() -> (
    None
):
    staff = _user("u-staff", "staff")
    invoices_repo = FakeInvoicesRepository({"inv-1": _invoice("inv-1")})
    receipts_repo = FakeReceiptsRepository(
        [_receipt("rec-abono", is_mixed=False, is_deleted=False)]
    )
    requests_repo = InvoiceCancellationRequestsRepository(
        FakeInvoiceCancellationRequestsDataSource(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
    )

    with pytest.raises(BusinessRuleException) as exc_info:
        await create_invoice_cancellation(
            CreateInvoiceCancellationRequest(
                invoiceId="inv-1", reason="Tiene abono"
            ),
            staff,
            invoices_repo=invoices_repo,  # type: ignore[arg-type]
            receipts_repo=receipts_repo,  # type: ignore[arg-type]
            app_settings_repo=FakeAppSettingsRepository(
                use_invoice_cancellations=True
            ),  # type: ignore[arg-type]
            requests_repo=requests_repo,
        )
    assert exc_info.value.code == "INVOICE_HAS_ACTIVE_RECEIPTS"


@pytest.mark.asyncio
async def test_create_invoice_cancellation_not_found_and_disabled() -> None:
    staff = _user("u-staff", "staff")
    requests_repo = InvoiceCancellationRequestsRepository(
        FakeInvoiceCancellationRequestsDataSource(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
    )

    with pytest.raises(NotFoundException) as not_found_exc:
        await create_invoice_cancellation(
            CreateInvoiceCancellationRequest(
                invoiceId="missing", reason="No existe"
            ),
            staff,
            invoices_repo=FakeInvoicesRepository({}),  # type: ignore[arg-type]
            receipts_repo=FakeReceiptsRepository(),  # type: ignore[arg-type]
            app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
            requests_repo=requests_repo,
        )
    assert not_found_exc.value.code == "INVOICE_NOT_FOUND"

    with pytest.raises(BusinessRuleException) as disabled_exc:
        await create_invoice_cancellation(
            CreateInvoiceCancellationRequest(
                invoiceId="inv-1", reason="Desactivado"
            ),
            staff,
            invoices_repo=FakeInvoicesRepository({"inv-1": _invoice("inv-1")}),  # type: ignore[arg-type]
            receipts_repo=FakeReceiptsRepository(),  # type: ignore[arg-type]
            app_settings_repo=FakeAppSettingsRepository(
                use_invoice_cancellations=False
            ),  # type: ignore[arg-type]
            requests_repo=requests_repo,
        )
    assert disabled_exc.value.code == "INVOICE_CANCELLATIONS_DISABLED"


@pytest.mark.asyncio
async def test_approve_invoice_cancellation_atomic_and_post_commit() -> None:
    staff = _user("u-staff", "staff")
    admin = _user("u-admin", "admin")
    invoice = _invoice("inv-1", branch_id="BR-001", status="completed")
    invoices_repo = FakeInvoicesRepository({"inv-1": invoice})
    products_repo = FakeProductsRepository()
    movements_repo = FakeProductMovementsRepository()
    receipts_repo = FakeReceiptsRepository()
    appointments_repo = FakeAppointmentsRepository()
    cash_repo = FakeCashMovementsRepository()
    requests_repo = InvoiceCancellationRequestsRepository(
        FakeInvoiceCancellationRequestsDataSource(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
    )
    created = await create_invoice_cancellation(
        CreateInvoiceCancellationRequest(
            invoiceId="inv-1", reason="Cliente devolvió"
        ),
        staff,
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        requests_repo=requests_repo,
    )

    cancel_pipeline = build_cancel_invoice_pipeline(
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        products_repo=products_repo,  # type: ignore[arg-type]
        receipts_repo=receipts_repo,  # type: ignore[arg-type]
        appointments_repo=appointments_repo,  # type: ignore[arg-type]
        product_movements_repo=movements_repo,  # type: ignore[arg-type]
        cash_movements_repo=cash_repo,  # type: ignore[arg-type]
    )
    sessions: list[FakeSession] = []
    notifier = FakeNotifier()

    approved = await approve_invoice_cancellation(
        created.id,
        admin,
        ApproveCancellationRequestBody(reviewNotes="Aprobado por admin"),
        requests_repo=requests_repo,
        cancel_pipeline=cancel_pipeline,
        session_factory=_make_session_factory(sessions),
        notifier=notifier,  # type: ignore[arg-type]
    )

    assert len(sessions) == 1
    assert sessions[0].committed is True
    assert approved.status == "approved"
    assert approved.reviewedBy is not None
    assert approved.reviewedBy.id == "u-admin"
    assert approved.reviewNotes == "Aprobado por admin"

    # Stock restored only for productType == "item"
    assert len(products_repo.attempts_calls) == 1
    assert products_repo.attempts_calls[0] == [
        QuantityAttempt(productId="prod-1", delta=2)
    ]

    # ProductMovement recorded with documentId = request.docNumber
    assert len(movements_repo.created_batches) == 1
    movement = movements_repo.created_batches[0][0]
    assert movement.type == "in"
    assert movement.subType == "invoice_cancellation"
    assert movement.documentId == "ANF-000001"
    assert movement.branchId == "BR-001"
    assert movement.quantity == 2

    # Receipts cancelled, appointment unlinked, cash refunded and invoice
    # marked cancelled
    assert receipts_repo.cancelled_ids == []
    assert len(cash_repo.created) == 1
    assert cash_repo.created[0].type == "out"
    assert cash_repo.created[0].amount == 15000
    assert appointments_repo.unlinked_calls == ["appt-1"]
    cancelled_inv = invoices_repo.invoices["inv-1"]
    assert cancelled_inv.status == "cancelled"
    assert cancelled_inv.amountPaid == 0
    assert cancelled_inv.cancellationRequestId == created.id

    # Post-commit notification sent
    assert len(notifier.notified) == 1
    assert notifier.notified[0].id == created.id


@pytest.mark.asyncio
async def test_reject_and_cancel_invoice_cancellation() -> None:
    staff = _user("u-staff", "staff")
    other_staff = _user("u-other", "staff")
    admin = _user("u-admin", "admin")
    invoices_repo = FakeInvoicesRepository({"inv-1": _invoice("inv-1")})
    requests_repo = InvoiceCancellationRequestsRepository(
        FakeInvoiceCancellationRequestsDataSource(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
    )

    req1 = await create_invoice_cancellation(
        CreateInvoiceCancellationRequest(invoiceId="inv-1", reason="Motivo 1"),
        staff,
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        receipts_repo=FakeReceiptsRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        requests_repo=requests_repo,
    )

    # Non-admin cannot reject
    with pytest.raises(BusinessRuleException) as forbid_reject:
        await reject_invoice_cancellation(
            req1.id,
            staff,
            RejectCancellationRequestBody(reviewNotes="No autorizado"),
            requests_repo=requests_repo,
        )
    assert forbid_reject.value.code == "CANCELLATION_REVIEW_FORBIDDEN"

    rejected = await reject_invoice_cancellation(
        req1.id,
        admin,
        RejectCancellationRequestBody(reviewNotes="Factura válida"),
        requests_repo=requests_repo,
    )
    assert rejected.status == "rejected"
    assert rejected.reviewNotes == "Factura válida"

    # Re-create for cancel test
    req2 = await create_invoice_cancellation(
        CreateInvoiceCancellationRequest(invoiceId="inv-1", reason="Motivo 2"),
        staff,
        invoices_repo=invoices_repo,  # type: ignore[arg-type]
        receipts_repo=FakeReceiptsRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        requests_repo=requests_repo,
    )
    with pytest.raises(BusinessRuleException) as forbid_cancel:
        await cancel_invoice_cancellation(
            req2.id, other_staff, requests_repo=requests_repo
        )
    assert forbid_cancel.value.code == "CANCELLATION_CANCEL_FORBIDDEN"

    cancelled = await cancel_invoice_cancellation(
        req2.id, staff, requests_repo=requests_repo
    )
    assert cancelled.status == "cancelled"

    with pytest.raises(BusinessRuleException) as not_pending:
        await cancel_invoice_cancellation(
            req2.id, admin, requests_repo=requests_repo
        )
    assert not_pending.value.code == "CANCELLATION_REQUEST_NOT_PENDING"
