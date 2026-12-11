from collections.abc import Iterator
from contextlib import asynccontextmanager, contextmanager
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest

from appointment_business.core.branches import BranchResolver
from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.devolutions import (
    cancel_devolution,
    complete_devolution,
)
from appointment_business.core.devolutions.pipeline.build_pipeline import (
    build_cancel_devolution_pipeline,
    build_complete_devolution_pipeline,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.invoices import cancel_invoice, complete_invoice
from appointment_business.core.invoices.pipeline.build_pipeline import (
    build_cancel_invoice_pipeline,
    build_complete_invoice_pipeline,
)
from appointment_business.core.tenant import reset_tenant, set_tenant
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestInDb,
    AppointmentRequestsRepository,
    CreateAppointmentRequest,
    UpdateAppointmentRequest,
)
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    AppointmentsRepository,
    CreateAppointment,
    UpdateAppointment,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementsRepository,
    CreateCashMovement,
    UpdateCashMovement,
)
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.devolutions import (
    CreateDevolution,
    DevolutionInDb,
    DevolutionsRepository,
    UpdateDevolution,
)
from appointment_business.repos.v1.invoice_cancellation_requests import (
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
)
from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoiceInDb,
    InvoicesRepository,
    UpdateInvoice,
)
from appointment_business.repos.v1.receipt_cancellation_requests import (
    BaseReceiptCancellationRequest,
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
    ReceiptInDb,
    ReceiptsRepository,
)
from appointment_business.repos.v1.users import UserInDb

BRANCH_A = "BR-0001"
BRANCH_B = "BR-0002"


@contextmanager
def _context(branch_id: str) -> Iterator[None]:
    token = set_tenant("tenant_demo", branch_id=branch_id)
    try:
        yield
    finally:
        reset_tenant(token)


class FakeBranchesRepository:
    def __init__(self, branch_ids: list[str]) -> None:
        self.branch_ids = branch_ids

    async def get_branch_by_id(self, branch_id: str) -> Any:
        if branch_id in self.branch_ids:
            return SimpleNamespace(id=branch_id)
        return None


class FakeCashMovementsDataSource:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {}
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    async def create_cash_movement(
        self, movement: dict[str, Any], session: Any = None
    ) -> None:
        self.created.append(movement)

    async def get_cash_movements(self, **_: Any) -> list[dict[str, Any]]:
        return []

    async def get_totals(self, **_: Any) -> dict[str, Any]:
        return {
            "totalIn": 0,
            "totalOut": 0,
            "netBalance": 0,
            "countIn": 0,
            "countOut": 0,
            "count": 0,
        }

    async def get_cash_movement_by_id(
        self, movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(movement_id)

    async def update_cash_movement_by_id(
        self,
        movement_id: str,
        movement: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(movement_id)
        if document is None:
            return None
        document.update(deepcopy(movement))
        self.updated.append(deepcopy(movement))
        return deepcopy(document)

    async def soft_delete_cash_movement_by_id(
        self,
        movement_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(movement_id)
        if document is None:
            return None
        document.update({"isDeleted": True, "updatedAt": deleted_at})
        self.deleted.append(movement_id)
        return deepcopy(document)


class FakeCountersRepository:
    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        return SimpleNamespace(value=1)


class FakeAppSettingsRepository:
    async def get_or_create_settings(self) -> AppSettingInDb:
        return AppSettingInDb(
            createdAt=1,
            enableBillingModule=True,
            enableProductsModule=True,
        )


def _cash_repository(
    branch_ids: list[str],
) -> tuple[CashMovementsRepository, FakeCashMovementsDataSource]:
    datasource = FakeCashMovementsDataSource()
    repository = CashMovementsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(FakeBranchesRepository(branch_ids)),  # type: ignore[arg-type]
    )
    return repository, datasource


def _user() -> UserInDb:
    return UserInDb(
        id="U1",
        username="user-U1",
        fullName="User U1",
        password="hashed",
        createdAt=1,
    )


def _movement(branch_id: str | None = None) -> CreateCashMovement:
    if branch_id is None:
        return CreateCashMovement(type="in", amount=100, reason="Fondo")
    return CreateCashMovement(
        branchId=branch_id, type="in", amount=100, reason="Fondo"
    )


def _client_info() -> ClientInfo:
    return ClientInfo(id="C1", fullName="Ana Pérez", phone="88888888")


def _user_info() -> UserInfo:
    return UserInfo(id="U1", username="user-U1", fullName="User U1")


def _sale_item() -> SaleItem:
    return SaleItem(
        product=ProductItem(
            id="P1", name="Crema", code="P1", productType="item"
        ),
        quantity=1,
        cost=200,
        price=1000,
    )


def _invoice(branch_id: str = BRANCH_A) -> InvoiceInDb:
    return InvoiceInDb(
        id="I1",
        docNumber="FAC-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=_user_info(),
        saleItems=[_sale_item()],
        status="completed",
        total=1000,
        createdAt=1,
    )


def _create_appointment() -> CreateAppointment:
    return CreateAppointment(
        reason="Consulta",
        clientId="C1",
        clientName="Ana Pérez",
        clientPhone="88888888",
        assignedUserId="U1",
        assignedUserName="User U1",
        createdByUserId="U1",
        startAt=1_000,
        endAt=2_000,
    )


def _appointment(branch_id: str = BRANCH_A) -> AppointmentInDb:
    data = _create_appointment().model_dump()
    data["branchId"] = branch_id
    return AppointmentInDb(id="A1", createdAt=1, **data)


def _appointment_request(
    branch_id: str = BRANCH_A, status: str = "pending"
) -> AppointmentRequestInDb:
    return AppointmentRequestInDb(
        id="AR1",
        branchId=branch_id,
        requesterName="Ana",
        phone="88888888",
        reason="Consulta",
        status=status,  # type: ignore[arg-type]
        createdAt=1,
    )


def _devolution(branch_id: str = BRANCH_A) -> DevolutionInDb:
    return DevolutionInDb(
        id="D1",
        docNumber="DEV-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=_client_info(),
        originalInvoiceId="I1",
        originalInvoiceDocNumber="FAC-000001",
        createdBy=_user_info(),
        createdAt=1,
    )


def _receipt(branch_id: str = BRANCH_A) -> ReceiptInDb:
    return ReceiptInDb(
        id="R1",
        docNumber="REC-000001",
        branchId=branch_id,
        clientId="C1",
        clientInfo=_client_info(),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1", docNumber="FAC-000001", amountApplied=1000
            )
        ],
        paymentMethod="cash",
        total=1000,
        createdBy=_user_info(),
        createdAt=1,
    )


def _cash_movement(branch_id: str = BRANCH_A) -> CashMovementInDb:
    return CashMovementInDb(
        id="M1",
        docNumber="MOV-000001",
        branchId=branch_id,
        type="in",
        amount=100,
        reason="Fondo",
        createdBy=_user_info(),
        createdAt=1,
    )


def _invoice_cancellation_request(
    branch_id: str = BRANCH_A,
) -> InvoiceCancellationRequestInDb:
    return InvoiceCancellationRequestInDb(
        id="ICR-1",
        docNumber="ANF-000001",
        branchId=branch_id,
        invoiceId="I1",
        invoiceDocNumber="FAC-000001",
        invoiceTotal=1000,
        invoicePaymentType="cash",
        invoiceStatus="completed",
        clientId="C1",
        clientInfo=_client_info(),
        reason="Cliente desistió",
        requestedBy=_user_info(),
        createdAt=1,
    )


def _receipt_cancellation_request(
    branch_id: str = BRANCH_A,
) -> BaseReceiptCancellationRequest:
    return BaseReceiptCancellationRequest(
        branchId=branch_id,
        receiptId="R1",
        receiptDocNumber="REC-000001",
        receiptTotal=1000,
        receiptPaymentMethod="cash",
        clientId="C1",
        clientInfo=_client_info(),
        reason="Cobro duplicado",
        requestedBy=_user_info(),
    )


def _receipt_cancellation_request_in_db(
    branch_id: str = BRANCH_A,
) -> ReceiptCancellationRequestInDb:
    data = _receipt_cancellation_request(branch_id).model_dump()
    data.update(
        {
            "id": "RCR-1",
            "docNumber": "ANR-000001",
            "status": "pending",
            "searchPrefixes": [],
            "createdAt": 1,
            "updatedAt": None,
            "isDeleted": False,
        }
    )
    return ReceiptCancellationRequestInDb(**data)


class FakeClientsRepository:
    async def get_client_by_id(self, client_id: str) -> ClientInDb | None:
        if client_id != "C1":
            return None
        return ClientInDb(
            id="C1",
            fullName="Ana Pérez",
            phone="88888888",
            email="ana@example.com",
            createdAt=1,
        )


class FakeInvoicesDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []

    async def create_invoice(
        self, invoice: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(invoice)
        return invoice

    async def get_invoices(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(invoice_id)

    async def update_invoice_by_id(
        self,
        invoice_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(invoice_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)


class FakeDevolutionsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    async def create_devolution(
        self, devolution: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(devolution)
        return devolution

    async def get_devolutions(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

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

    async def get_devolution_by_id(
        self, devolution_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(devolution_id)

    async def update_devolution_by_id(
        self,
        devolution_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(devolution_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)

    async def delete_devolution_by_id(
        self, devolution_id: str
    ) -> dict[str, Any] | None:
        document = self.documents.get(devolution_id)
        if document is None:
            return None
        document["isDeleted"] = True
        self.deleted.append(devolution_id)
        return deepcopy(document)


class FakeReceiptsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.cancelled: list[str] = []
        self.mixed_cancelled: list[str] = []

    async def create_receipt(
        self, receipt: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(receipt)
        return receipt

    async def get_receipts(self, **kwargs: Any) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_receipt_by_id(
        self, receipt_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(receipt_id)

    async def cancel_receipt_by_id(
        self,
        receipt_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(receipt_id)
        if document is None:
            return None
        document.update(
            {
                "cancelledBy": cancelled_by,
                "cancellationReason": reason,
                "cancelledAt": 2,
            }
        )
        self.cancelled.append(receipt_id)
        return deepcopy(document)

    async def cancel_mixed_receipts_for_invoice(
        self,
        invoice_id: str,
        cancelled_by: dict[str, Any],
        reason: str,
        session: Any = None,
        cancellation_request_id: str | None = None,
    ) -> int:
        self.mixed_cancelled.append(invoice_id)
        return 1


class FakeAppointmentsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    async def get_appointments_for_overlap(
        self, *args: Any, **kwargs: Any
    ) -> list[dict[str, Any]]:
        return []

    async def create_appointment(
        self, appointment: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(appointment)
        return appointment

    async def get_appointments_in_range(
        self, *args: Any, **kwargs: Any
    ) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_appointment_by_id(
        self, appointment_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(appointment_id)

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        appointment: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_id)
        if document is None:
            return None
        document.update(deepcopy(appointment))
        self.updated.append(deepcopy(appointment))
        return deepcopy(document)

    async def delete_appointment_by_id(
        self, appointment_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_id)
        if document is None:
            return None
        document["isDeleted"] = True
        self.deleted.append(appointment_id)
        return deepcopy(document)


class FakeAppointmentRequestsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    async def create_appointment_request(
        self, appointment_request: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(appointment_request)
        return appointment_request

    async def get_appointment_requests(
        self, **kwargs: Any
    ) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_appointment_request_by_id(
        self, appointment_request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(appointment_request_id)

    async def update_appointment_request_by_id(
        self,
        appointment_request_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_request_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)

    async def delete_appointment_request_by_id(
        self, appointment_request_id: str
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_request_id)
        if document is None:
            return None
        document["isDeleted"] = True
        self.deleted.append(appointment_request_id)
        return deepcopy(document)


class FakeInvoiceCancellationRequestsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

    async def create_invoice_cancellation_request(
        self, request: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(request)
        return request

    async def get_invoice_cancellation_requests(
        self, **kwargs: Any
    ) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_invoice_cancellation_request_by_id(
        self, request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(request_id)

    async def update_invoice_cancellation_request_by_id(
        self,
        request_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(request_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)

    async def delete_invoice_cancellation_request_by_id(
        self, request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(request_id)
        if document is None:
            return None
        document["isDeleted"] = True
        self.deleted.append(request_id)
        return deepcopy(document)


class FakeReceiptCancellationRequestsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.created: list[dict[str, Any]] = []
        self.list_calls: list[dict[str, Any]] = []
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.updated: list[dict[str, Any]] = []

    async def create_receipt_cancellation_request(
        self, request: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(request)
        return request

    async def get_receipt_cancellation_requests(
        self, **kwargs: Any
    ) -> list[dict[str, Any]]:
        self.list_calls.append(kwargs)
        return []

    async def get_receipt_cancellation_request_by_id(
        self, request_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(request_id)

    async def update_receipt_cancellation_request_by_id(
        self,
        request_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(request_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)


class FakeDevolutionsInvoicesRepository:
    clients_repo = FakeClientsRepository()

    def __init__(self, invoice: InvoiceInDb | None = None) -> None:
        self.invoice = invoice or _invoice()

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        if invoice_id != self.invoice.id:
            return None
        return self.invoice


class FakeStockProductsRepository:
    def __init__(self, quantity: int = 5) -> None:
        self.quantity = quantity
        self.attempts: list[dict[str, Any]] = []

    async def apply_quantity_attempts(
        self,
        attempts: list[Any],
        branch_id: str,
        updated_at: int | None = None,
        session: Any = None,
    ) -> None:
        self.attempts.append(
            {
                "attempts": deepcopy(attempts),
                "branch_id": branch_id,
                "session": session,
            }
        )
        for attempt in attempts:
            self.quantity += attempt.delta


class FakeRollbackMovementsRepository:
    def __init__(self) -> None:
        self.created: list[Any] = []
        self.batches: list[list[Any]] = []

    async def create_movements_batch(
        self,
        movements: list[Any],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[Any]:
        self.batches.append(list(movements))
        self.created.extend(movements)
        return list(movements)

    async def create_product_movement(
        self,
        movement: Any,
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> Any:
        self.created.append(movement)
        return movement


class EmptyReceiptsRepository:
    async def get_receipts_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[Any]:
        return []


def _rollback_session_factory(
    snapshot: Any,
    restore: Any,
) -> Any:
    class RollbackTransaction:
        async def __aenter__(self) -> None:
            self.saved = snapshot()

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None,
            *_: object,
        ) -> None:
            if exc_type is not None:
                restore(self.saved)

    class FakeSession:
        async def start_transaction(self) -> RollbackTransaction:
            return RollbackTransaction()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield FakeSession()

    return session_factory


def _noop_session_factory() -> Any:
    class NoopTransaction:
        async def __aenter__(self) -> None:
            return None

        async def __aexit__(self, *_: object) -> None:
            return None

    class FakeSession:
        async def start_transaction(self) -> NoopTransaction:
            return NoopTransaction()

    @asynccontextmanager
    async def session_factory() -> Any:
        yield FakeSession()

    return session_factory


@pytest.mark.asyncio
async def test_resolver_uses_context_when_body_omits_branch() -> None:
    resolver = BranchResolver(FakeBranchesRepository([BRANCH_A]))  # type: ignore[arg-type]

    with _context(BRANCH_A):
        assert await resolver.resolve(None) == BRANCH_A


@pytest.mark.asyncio
async def test_resolver_requires_branch_when_body_and_context_are_empty() -> None:
    resolver = BranchResolver(FakeBranchesRepository([ORIGIN_BRANCH_ID]))  # type: ignore[arg-type]

    with pytest.raises(BusinessRuleException) as error:
        await resolver.resolve(None)

    assert error.value.code == "BRANCH_REQUIRED"


@pytest.mark.asyncio
async def test_resolver_rejects_body_branch_mismatch() -> None:
    resolver = BranchResolver(FakeBranchesRepository([BRANCH_A, BRANCH_B]))  # type: ignore[arg-type]

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await resolver.resolve(BRANCH_B)

    assert error.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_resolver_accepts_explicit_branch_without_context() -> None:
    resolver = BranchResolver(FakeBranchesRepository([BRANCH_B]))  # type: ignore[arg-type]

    assert await resolver.resolve(BRANCH_B) == BRANCH_B


@pytest.mark.asyncio
async def test_resolver_rejects_missing_branch() -> None:
    resolver = BranchResolver(FakeBranchesRepository([BRANCH_A]))  # type: ignore[arg-type]

    with _context("BR-9999"), pytest.raises(NotFoundException) as error:
        await resolver.resolve(None)

    assert error.value.code == "BRANCH_NOT_FOUND"


@pytest.mark.asyncio
async def test_resolver_rejects_explicit_unknown_branch_without_context() -> (
    None
):
    resolver = BranchResolver(FakeBranchesRepository([BRANCH_A]))  # type: ignore[arg-type]

    with pytest.raises(NotFoundException) as error:
        await resolver.resolve("BR-9999")

    assert error.value.code == "BRANCH_NOT_FOUND"


@pytest.mark.asyncio
async def test_cash_movement_write_omitted_branch_uses_context() -> None:
    repository, datasource = _cash_repository([BRANCH_A])

    with _context(BRANCH_A):
        movement = await repository.create_cash_movement(_movement(), _user())

    assert movement.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_cash_movement_write_rejects_body_mismatch() -> None:
    repository, datasource = _cash_repository([BRANCH_A, BRANCH_B])

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_cash_movement(
            _movement(BRANCH_B), _user()
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_cash_movement_write_rejects_unknown_branch() -> None:
    repository, datasource = _cash_repository([BRANCH_A])

    with _context("BR-9999"), pytest.raises(NotFoundException) as error:
        await repository.create_cash_movement(
            _movement("BR-9999"), _user()
        )

    assert error.value.code == "BRANCH_NOT_FOUND"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_list_query_rejects_unknown_branch_but_not_mismatch() -> None:
    repository, _ = _cash_repository([BRANCH_A, BRANCH_B])

    with _context(BRANCH_A), pytest.raises(NotFoundException) as error:
        await repository.get_cash_movements(branch_id="BR-9999")

    assert error.value.code == "BRANCH_NOT_FOUND"

    # A different existing branch is valid for a report/list filter; mismatch
    # is only enforced for writes.
    with _context(BRANCH_A):
        rows = await repository.get_cash_movements(branch_id=BRANCH_B)

    assert rows == []

# ---------------------------------------------------------------------------
# BranchResolver in every write flow
# ---------------------------------------------------------------------------


def _invoice_repository(
    branch_ids: list[str],
) -> tuple[InvoicesRepository, FakeInvoicesDataSource]:
    datasource = FakeInvoicesDataSource()
    repository = InvoicesRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository(branch_ids)
        ),
    )
    return repository, datasource


def _devolution_repository(
    branch_ids: list[str],
    invoice: InvoiceInDb | None = None,
) -> tuple[DevolutionsRepository, FakeDevolutionsDataSource]:
    datasource = FakeDevolutionsDataSource()
    repository = DevolutionsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        invoices_repo=FakeDevolutionsInvoicesRepository(invoice),  # type: ignore[arg-type]
        products_repo=SimpleNamespace(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository(branch_ids)
        ),
    )
    return repository, datasource


def _receipt_repository(
    branch_ids: list[str],
) -> tuple[ReceiptsRepository, FakeReceiptsDataSource]:
    datasource = FakeReceiptsDataSource()
    repository = ReceiptsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        invoices_repo=SimpleNamespace(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        bank_accounts_repo=SimpleNamespace(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository(branch_ids)
        ),
    )
    return repository, datasource


@pytest.mark.asyncio
async def test_invoice_write_omitted_branch_uses_context() -> None:
    repository, datasource = _invoice_repository([BRANCH_A])

    with _context(BRANCH_A):
        invoice = await repository.create_invoice(
            CreateInvoice(clientId="C1", saleItems=[_sale_item()]),
            _user(),
        )

    assert invoice.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_invoice_write_rejects_body_branch_mismatch() -> None:
    repository, datasource = _invoice_repository([BRANCH_A, BRANCH_B])

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_invoice(
            CreateInvoice(
                branchId=BRANCH_B,
                clientId="C1",
                saleItems=[_sale_item()],
            ),
            _user(),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_invoice_write_rejects_unknown_header_branch() -> None:
    repository, datasource = _invoice_repository([BRANCH_A])

    with _context("BR-9999"), pytest.raises(NotFoundException) as error:
        await repository.create_invoice(
            CreateInvoice(clientId="C1", saleItems=[_sale_item()]),
            _user(),
        )

    assert error.value.code == "BRANCH_NOT_FOUND"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_devolution_write_omitted_branch_uses_context() -> None:
    repository, datasource = _devolution_repository([BRANCH_A])

    with _context(BRANCH_A):
        devolution = await repository.create_devolution(
            CreateDevolution(
                clientId="C1",
                originalInvoiceId="I1",
                returnedItems=[_sale_item()],
            ),
            _user(),
        )

    assert devolution.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_devolution_write_rejects_body_branch_mismatch() -> None:
    repository, datasource = _devolution_repository([BRANCH_A, BRANCH_B])

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_devolution(
            CreateDevolution(
                branchId=BRANCH_B,
                clientId="C1",
                originalInvoiceId="I1",
                returnedItems=[_sale_item()],
            ),
            _user(),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_devolution_write_rejects_unknown_header_branch() -> None:
    repository, datasource = _devolution_repository([BRANCH_A])

    with _context("BR-9999"), pytest.raises(NotFoundException) as error:
        await repository.create_devolution(
            CreateDevolution(
                clientId="C1",
                originalInvoiceId="I1",
                returnedItems=[_sale_item()],
            ),
            _user(),
        )

    assert error.value.code == "BRANCH_NOT_FOUND"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_receipt_write_omitted_branch_uses_context() -> None:
    repository, datasource = _receipt_repository([BRANCH_A])

    with _context(BRANCH_A):
        receipt = await repository.create_receipt(
            CreateReceipt(
                clientId="C1",
                clientInfo=_client_info(),
                appliedInvoices=[
                    AppliedInvoice(
                        invoiceId="I1",
                        docNumber="FAC-000001",
                        amountApplied=500,
                    )
                ],
                paymentMethod="cash",
                total=500,
            ),
            _user(),
            apply_payments=False,
        )

    assert receipt.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_receipt_write_rejects_body_branch_mismatch() -> None:
    repository, datasource = _receipt_repository([BRANCH_A, BRANCH_B])

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt(
            CreateReceipt(
                branchId=BRANCH_B,
                clientId="C1",
                clientInfo=_client_info(),
                paymentMethod="cash",
                total=500,
            ),
            _user(),
            apply_payments=False,
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_appointment_write_omitted_branch_uses_context() -> None:
    datasource = FakeAppointmentsDataSource()
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )

    with _context(BRANCH_A):
        appointment = await repository.create_appointment(
            _create_appointment()
        )

    assert appointment.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_appointment_write_rejects_body_branch_mismatch() -> None:
    datasource = FakeAppointmentsDataSource()
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )
    create = _create_appointment().model_copy(
        update={"branchId": BRANCH_B}
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment(create)

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_appointment_request_write_omitted_branch_uses_context() -> None:
    datasource = FakeAppointmentRequestsDataSource()
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )

    with _context(BRANCH_A):
        request = await repository.create_appointment_request(
            CreateAppointmentRequest(
                requesterName="Ana Pérez",
                phone="88888888",
                reason="Consulta",
            )
        )

    assert request.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_appointment_request_write_rejects_body_mismatch() -> None:
    datasource = FakeAppointmentRequestsDataSource()
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_appointment_request(
            CreateAppointmentRequest(
                branchId=BRANCH_B,
                requesterName="Ana Pérez",
                phone="88888888",
                reason="Consulta",
            )
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_invoice_cancellation_write_uses_context_branch() -> None:
    datasource = FakeInvoiceCancellationRequestsDataSource()
    repository = InvoiceCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )

    with _context(BRANCH_A):
        saved = await repository.save_request(
            _invoice_cancellation_request(BRANCH_A)
        )

    assert saved.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_invoice_cancellation_write_rejects_branch_mismatch() -> None:
    datasource = FakeInvoiceCancellationRequestsDataSource()
    repository = InvoiceCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.save_request(
            _invoice_cancellation_request(BRANCH_B)
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_receipt_cancellation_write_uses_context_branch() -> None:
    datasource = FakeReceiptCancellationRequestsDataSource()
    repository = ReceiptCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )

    with _context(BRANCH_A):
        saved = await repository.create_receipt_cancellation_request(
            _receipt_cancellation_request(BRANCH_A)
        )

    assert saved.branchId == BRANCH_A
    assert datasource.created[0]["branchId"] == BRANCH_A


@pytest.mark.asyncio
async def test_receipt_cancellation_write_rejects_branch_mismatch() -> None:
    datasource = FakeReceiptCancellationRequestsDataSource()
    repository = ReceiptCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.create_receipt_cancellation_request(
            _receipt_cancellation_request(BRANCH_B)
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_list_queries_reject_unknown_branch() -> None:
    invoice_repo, invoice_ds = _invoice_repository([BRANCH_A])
    devolution_repo, devolution_ds = _devolution_repository([BRANCH_A])
    receipt_repo, receipt_ds = _receipt_repository([BRANCH_A])
    appointments_ds = FakeAppointmentsDataSource()
    appointments_repo = AppointmentsRepository(  # type: ignore[arg-type]
        appointments_ds,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )
    requests_ds = FakeAppointmentRequestsDataSource()
    requests_repo = AppointmentRequestsRepository(  # type: ignore[arg-type]
        requests_ds,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )
    invoice_cancellation_ds = FakeInvoiceCancellationRequestsDataSource()
    invoice_cancellation_repo = InvoiceCancellationRequestsRepository(  # type: ignore[arg-type]
        invoice_cancellation_ds,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )
    receipt_cancellation_ds = FakeReceiptCancellationRequestsDataSource()
    receipt_cancellation_repo = ReceiptCancellationRequestsRepository(  # type: ignore[arg-type]
        receipt_cancellation_ds,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A])
        ),
    )

    with _context(BRANCH_A):
        with pytest.raises(NotFoundException):
            await invoice_repo.get_invoices(branch_id="BR-9999")
        with pytest.raises(NotFoundException):
            await devolution_repo.get_devolutions(branch_id="BR-9999")
        with pytest.raises(NotFoundException):
            await receipt_repo.get_receipts(branch_id="BR-9999")
        with pytest.raises(NotFoundException):
            await appointments_repo.get_appointments_in_range(
                0, 1000, branch_id="BR-9999"
            )
        with pytest.raises(NotFoundException):
            await requests_repo.get_appointment_requests(
                branch_id="BR-9999"
            )
        with pytest.raises(NotFoundException):
            await invoice_cancellation_repo.get_invoice_cancellation_requests(
                branch_id="BR-9999"
            )
        with pytest.raises(NotFoundException):
            await receipt_cancellation_repo.get_receipt_cancellation_requests(
                branch_id="BR-9999"
            )

    assert invoice_ds.list_calls == []
    assert devolution_ds.list_calls == []
    assert receipt_ds.list_calls == []
    assert appointments_ds.list_calls == []
    assert requests_ds.list_calls == []
    assert invoice_cancellation_ds.list_calls == []
    assert receipt_cancellation_ds.list_calls == []

@pytest.mark.asyncio
async def test_appointment_update_rejects_body_branch_mismatch() -> None:
    datasource = FakeAppointmentsDataSource([_appointment(BRANCH_A).model_dump()])
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_by_id(
            "A1", UpdateAppointment(branchId=BRANCH_B)
        )

    assert error.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_appointment_request_update_rejects_body_branch_mismatch() -> None:
    datasource = FakeAppointmentRequestsDataSource(
        [_appointment_request(BRANCH_A).model_dump()]
    )
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=BranchResolver(  # type: ignore[arg-type]
            FakeBranchesRepository([BRANCH_A, BRANCH_B])
        ),
    )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest(branchId=BRANCH_B)
        )

    assert error.value.code == "BRANCH_MISMATCH"


# ---------------------------------------------------------------------------
# H23 - updates/deletes are branch-scoped
# ---------------------------------------------------------------------------


def _resolver(branch_ids: list[str] | None = None) -> BranchResolver:
    return BranchResolver(  # type: ignore[arg-type]
        FakeBranchesRepository(
            branch_ids or [ORIGIN_BRANCH_ID, BRANCH_A, BRANCH_B]
        )
    )


@pytest.mark.asyncio
async def test_assert_document_branch_matrix() -> None:
    resolver = _resolver()

    with _context(BRANCH_A):
        assert (
            await resolver.assert_document_branch(BRANCH_A) == BRANCH_A
        )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as mismatch:
        await resolver.assert_document_branch(BRANCH_B)
    assert mismatch.value.code == "BRANCH_MISMATCH"

    with pytest.raises(BusinessRuleException) as required:
        await resolver.assert_document_branch(BRANCH_A)
    assert required.value.code == "BRANCH_REQUIRED"

    with _context(ORIGIN_BRANCH_ID):
        assert (
            await resolver.assert_document_branch(None) == ORIGIN_BRANCH_ID
        )

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as legacy:
        await resolver.assert_document_branch(None)
    assert legacy.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_assert_document_branch_requires_existing_context() -> None:
    resolver = _resolver([BRANCH_A])

    with _context("BR-9999"), pytest.raises(NotFoundException) as error:
        await resolver.assert_document_branch("BR-9999")

    assert error.value.code == "BRANCH_NOT_FOUND"


@pytest.mark.asyncio
async def test_appointment_update_and_delete_are_branch_scoped() -> None:
    datasource = FakeAppointmentsDataSource([_appointment(BRANCH_A).model_dump()])
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        updated = await repository.update_appointment_by_id(
            "A1", UpdateAppointment(title="Actualizada")
        )
    assert updated is not None
    assert datasource.updated

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as update_err:
        await repository.update_appointment_by_id(
            "A1", UpdateAppointment(title="Otra")
        )
    assert update_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as empty_err:
        await repository.update_appointment_by_id("A1", UpdateAppointment())
    assert empty_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_A):
        updates_before = len(datasource.updated)
        document_before = deepcopy(datasource.documents["A1"])
        empty = await repository.update_appointment_by_id(
            "A1", UpdateAppointment()
        )
    assert empty is not None
    assert empty.id == "A1"
    assert len(datasource.updated) == updates_before
    assert datasource.documents["A1"] == document_before

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as delete_err:
        await repository.delete_appointment_by_id("A1")
    assert delete_err.value.code == "BRANCH_MISMATCH"
    assert datasource.deleted == []

    with pytest.raises(BusinessRuleException) as required:
        await repository.delete_appointment_by_id("A1")
    assert required.value.code == "BRANCH_REQUIRED"

    with _context(BRANCH_A):
        deleted = await repository.delete_appointment_by_id("A1")
    assert deleted is not None
    assert deleted.isDeleted is True
    assert datasource.deleted == ["A1"]


@pytest.mark.asyncio
async def test_appointment_request_mutations_are_branch_scoped() -> None:
    datasource = FakeAppointmentRequestsDataSource(
        [_appointment_request(BRANCH_A).model_dump()]
    )
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        updated = await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest(reason="Actualizada")
        )
    assert updated is not None

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as update_err:
        await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest(reason="Otra")
        )
    assert update_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as empty_err:
        await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest()
        )
    assert empty_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_A):
        updates_before = len(datasource.updated)
        document_before = deepcopy(datasource.documents["AR1"])
        empty = await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest()
        )
    assert empty is not None
    assert empty.id == "AR1"
    assert len(datasource.updated) == updates_before
    assert datasource.documents["AR1"] == document_before

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as reject_err:
        await repository.mark_rejected(
            "AR1",
            rejection_reason="Sin cupo",
            resolved_by_user_id="U1",
        )
    assert reject_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as approve_err:
        await repository.mark_approved(
            "AR1",
            resolved_appointment_id="A1",
            resolved_client_id="C1",
            resolved_by_user_id="U1",
        )
    assert approve_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as delete_err:
        await repository.delete_appointment_request_by_id("AR1")
    assert delete_err.value.code == "BRANCH_MISMATCH"
    assert datasource.deleted == []

    with _context(BRANCH_A):
        deleted = await repository.delete_appointment_request_by_id("AR1")
    assert deleted is not None
    assert deleted.isDeleted is True
    assert datasource.deleted == ["AR1"]


@pytest.mark.asyncio
async def test_invoice_updates_are_branch_scoped() -> None:
    datasource = FakeInvoicesDataSource([_invoice(BRANCH_A).model_dump()])
    repository = InvoicesRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        updated = await repository.update_invoice_fields(
            "I1", {"description": "Actualizada"}
        )
    assert updated is not None

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as fields_err:
        await repository.update_invoice_fields("I1", {"description": "Otra"})
    assert fields_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as update_err:
        await repository.update_invoice_by_id(
            "I1", UpdateInvoice(description="Otra")
        )
    assert update_err.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_devolution_mutations_are_branch_scoped() -> None:
    datasource = FakeDevolutionsDataSource([_devolution(BRANCH_A).model_dump()])
    repository = DevolutionsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        updated = await repository.update_devolution_fields(
            "D1", {"description": "Actualizada"}
        )
    assert updated is not None

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as fields_err:
        await repository.update_devolution_fields(
            "D1", {"description": "Otra"}
        )
    assert fields_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as delete_err:
        await repository.delete_devolution_by_id("D1")
    assert delete_err.value.code == "BRANCH_MISMATCH"
    assert datasource.deleted == []

    with _context(BRANCH_A):
        deleted = await repository.delete_devolution_by_id("D1")
    assert deleted is not None
    assert deleted.isDeleted is True
    assert datasource.deleted == ["D1"]


@pytest.mark.asyncio
async def test_devolution_update_checks_branch_before_status() -> None:
    datasource = FakeDevolutionsDataSource([_devolution(BRANCH_A).model_dump()])
    repository = DevolutionsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    # El documento está completed; el guard de sucursal debe preceder a
    # DEVOLUTION_NOT_PENDING.
    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await repository.update_devolution(
            "D1", UpdateDevolution(description="Otra")
        )

    assert error.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_cash_movement_mutations_are_branch_scoped() -> None:
    datasource = FakeCashMovementsDataSource()
    datasource.documents["M1"] = _cash_movement(BRANCH_A).model_dump()
    repository = CashMovementsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        updated = await repository.update_cash_movement(
            "M1", UpdateCashMovement(reason="Corrección"), _user()
        )
    assert updated is not None

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as update_err:
        await repository.update_cash_movement(
            "M1", UpdateCashMovement(reason="Otra"), _user()
        )
    assert update_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as delete_err:
        await repository.delete_cash_movement("M1", _user())
    assert delete_err.value.code == "BRANCH_MISMATCH"
    assert datasource.deleted == []

    with _context(BRANCH_A):
        deleted = await repository.delete_cash_movement("M1", _user())
    assert deleted is not None
    assert deleted.isDeleted is True
    assert datasource.deleted == ["M1"]


@pytest.mark.asyncio
async def test_cash_movement_legacy_document_defaults_to_origin() -> None:
    legacy = _cash_movement(BRANCH_A).model_dump()
    legacy.pop("branchId")
    datasource = FakeCashMovementsDataSource()
    datasource.documents["M1"] = legacy
    repository = CashMovementsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(ORIGIN_BRANCH_ID):
        updated = await repository.update_cash_movement(
            "M1", UpdateCashMovement(reason="Origen"), _user()
        )
    assert updated is not None

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.delete_cash_movement("M1", _user())
    assert error.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_receipt_cancellation_is_branch_scoped() -> None:
    datasource = FakeReceiptsDataSource([_receipt(BRANCH_A).model_dump()])
    repository = ReceiptsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        cancelled = await repository.mark_receipt_cancelled(
            "R1", _user(), "Motivo"
        )
    assert cancelled.cancelledAt is not None

    datasource.documents["R1"] = _receipt(BRANCH_A).model_dump()
    cancelled_before = list(datasource.cancelled)
    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as cancel_err:
        await repository.cancel_receipt("R1", _user(), "Motivo")
    assert cancel_err.value.code == "BRANCH_MISMATCH"
    assert datasource.cancelled == cancelled_before


@pytest.mark.asyncio
async def test_cancellation_requests_are_branch_scoped() -> None:
    invoice_datasource = FakeInvoiceCancellationRequestsDataSource(
        [_invoice_cancellation_request(BRANCH_A).model_dump()]
    )
    invoice_repository = InvoiceCancellationRequestsRepository(  # type: ignore[arg-type]
        invoice_datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as update_err:
        await invoice_repository.update_invoice_cancellation_request_fields(
            "ICR-1", {"reviewNotes": "Otra"}
        )
    assert update_err.value.code == "BRANCH_MISMATCH"

    with _context(BRANCH_A):
        updated = await invoice_repository.update_invoice_cancellation_request_fields(
            "ICR-1", {"reviewNotes": "Misma sucursal"}
        )
    assert updated is not None

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as delete_err:
        await invoice_repository.delete_invoice_cancellation_request_by_id(
            "ICR-1"
        )
    assert delete_err.value.code == "BRANCH_MISMATCH"
    assert invoice_datasource.deleted == []

    with _context(BRANCH_A):
        deleted = await invoice_repository.delete_invoice_cancellation_request_by_id(
            "ICR-1"
        )
    assert deleted is not None
    assert invoice_datasource.deleted == ["ICR-1"]

    receipt_datasource = FakeReceiptCancellationRequestsDataSource(
        [_receipt_cancellation_request_in_db(BRANCH_A).model_dump()]
    )
    receipt_repository = ReceiptCancellationRequestsRepository(  # type: ignore[arg-type]
        receipt_datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as status_err:
        await receipt_repository.update_status("RCR-1", status="approved")
    assert status_err.value.code == "BRANCH_MISMATCH"
    assert receipt_datasource.updated == []

    with _context(BRANCH_A):
        updated_status = await receipt_repository.update_status(
            "RCR-1", status="approved"
        )
    assert updated_status.status == "approved"
    assert len(receipt_datasource.updated) == 1

@pytest.mark.asyncio
async def test_empty_appointment_update_is_branch_scoped() -> None:
    datasource = FakeAppointmentsDataSource(
        [_appointment(BRANCH_A).model_dump()]
    )
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_by_id("A1", UpdateAppointment())

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.updated == []


@pytest.mark.asyncio
async def test_empty_appointment_request_update_is_branch_scoped() -> None:
    datasource = FakeAppointmentRequestsDataSource(
        [_appointment_request(BRANCH_A).model_dump()]
    )
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await repository.update_appointment_request_by_id(
            "AR1", UpdateAppointmentRequest()
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.updated == []


@pytest.mark.asyncio
async def test_invoice_legacy_document_defaults_to_origin() -> None:
    legacy = _invoice(BRANCH_A).model_dump()
    legacy.pop("branchId")
    datasource = FakeInvoicesDataSource([legacy])
    repository = InvoicesRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(ORIGIN_BRANCH_ID):
        updated = await repository.update_invoice_fields(
            "I1", {"description": "Origen"}
        )
    assert updated is not None

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as error:
        await repository.update_invoice_fields("I1", {"description": "Otra"})
    assert error.value.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_devolution_legacy_document_defaults_to_origin() -> None:
    legacy = _devolution(BRANCH_A).model_dump()
    legacy.pop("branchId")
    datasource = FakeDevolutionsDataSource([legacy])
    repository = DevolutionsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(ORIGIN_BRANCH_ID):
        deleted = await repository.delete_devolution_by_id("D1")
    assert deleted is not None
    assert datasource.deleted == ["D1"]


@pytest.mark.asyncio
async def test_cancel_mixed_receipts_checks_invoice_branch() -> None:
    datasource = FakeReceiptsDataSource(
        [_receipt(BRANCH_A).model_dump()]
    )
    repository = ReceiptsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        invoices_repo=FakeDevolutionsInvoicesRepository(_invoice(BRANCH_A)),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_A):
        count = await repository.cancel_mixed_receipts_for_invoice(
            "I1", _user(), "Motivo"
        )
    assert count == 1
    assert datasource.mixed_cancelled == ["I1"]

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await repository.cancel_mixed_receipts_for_invoice(
            "I1", _user(), "Motivo"
        )
    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.mixed_cancelled == ["I1"]

@pytest.mark.asyncio
async def test_complete_invoice_cross_branch_rolls_back_stock_and_invoice() -> (
    None
):
    invoice = _invoice(BRANCH_A).model_copy(update={"status": "draft"})
    invoice_ds = FakeInvoicesDataSource([invoice.model_dump()])
    invoices_repo = InvoicesRepository(  # type: ignore[arg-type]
        invoice_ds,  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    pipeline = build_complete_invoice_pipeline(
        invoices_repo=invoices_repo,
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        products_repo=products,  # type: ignore[arg-type]
        receipts_repo=EmptyReceiptsRepository(),  # type: ignore[arg-type]
        appointments_repo=SimpleNamespace(),  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
        bank_accounts_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )

    def snapshot() -> dict[str, Any]:
        return {
            "documents": deepcopy(invoice_ds.documents),
            "quantity": products.quantity,
            "created": list(movements.created),
            "batches": deepcopy(movements.batches),
        }

    def restore(state: dict[str, Any]) -> None:
        invoice_ds.documents = state["documents"]
        products.quantity = state["quantity"]
        movements.created = state["created"]
        movements.batches = state["batches"]

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await complete_invoice(
            "I1",
            _user(),
            pipeline=pipeline,
            session_factory=_rollback_session_factory(snapshot, restore),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert invoice_ds.documents["I1"]["status"] == "draft"
    assert products.quantity == 5
    assert movements.created == []


@pytest.mark.asyncio
async def test_cancel_invoice_cross_branch_rolls_back_stock_and_invoice() -> (
    None
):
    invoice = _invoice(BRANCH_A)
    invoice_ds = FakeInvoicesDataSource([invoice.model_dump()])
    invoices_repo = InvoicesRepository(  # type: ignore[arg-type]
        invoice_ds,  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    pipeline = build_cancel_invoice_pipeline(
        invoices_repo=invoices_repo,
        products_repo=products,  # type: ignore[arg-type]
        receipts_repo=EmptyReceiptsRepository(),  # type: ignore[arg-type]
        appointments_repo=SimpleNamespace(),  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
        cash_movements_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )

    def snapshot() -> dict[str, Any]:
        return {
            "documents": deepcopy(invoice_ds.documents),
            "quantity": products.quantity,
            "created": list(movements.created),
            "batches": deepcopy(movements.batches),
        }

    def restore(state: dict[str, Any]) -> None:
        invoice_ds.documents = state["documents"]
        products.quantity = state["quantity"]
        movements.created = state["created"]
        movements.batches = state["batches"]

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await cancel_invoice(
            "I1",
            _user(),
            pipeline=pipeline,
            session_factory=_rollback_session_factory(snapshot, restore),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert invoice_ds.documents["I1"]["status"] == "completed"
    assert products.quantity == 5
    assert movements.created == []


def _devolution_repository_for_rollback(
    devolution_ds: FakeDevolutionsDataSource,
    products: FakeStockProductsRepository,
    movements: FakeRollbackMovementsRepository,
    invoice: InvoiceInDb,
) -> DevolutionsRepository:
    return DevolutionsRepository(  # type: ignore[arg-type]
        devolution_ds,  # type: ignore[arg-type]
        invoices_repo=FakeDevolutionsInvoicesRepository(invoice),  # type: ignore[arg-type]
        products_repo=products,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )


@pytest.mark.asyncio
async def test_complete_devolution_cross_branch_rolls_back_stock() -> None:
    invoice = _invoice(BRANCH_A)
    devolution = _devolution(BRANCH_A).model_copy(
        update={"status": "pending", "returnedItems": [_sale_item()]}
    )
    devolution_ds = FakeDevolutionsDataSource(
        [devolution.model_dump()]
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    repository = _devolution_repository_for_rollback(
        devolution_ds, products, movements, invoice
    )
    pipeline = build_complete_devolution_pipeline(
        devolutions_repo=repository,
        invoices_repo=FakeDevolutionsInvoicesRepository(invoice),  # type: ignore[arg-type]
        products_repo=products,  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
    )

    def snapshot() -> dict[str, Any]:
        return {
            "documents": deepcopy(devolution_ds.documents),
            "quantity": products.quantity,
            "created": list(movements.created),
            "batches": deepcopy(movements.batches),
        }

    def restore(state: dict[str, Any]) -> None:
        devolution_ds.documents = state["documents"]
        products.quantity = state["quantity"]
        movements.created = state["created"]
        movements.batches = state["batches"]

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await complete_devolution(
            "D1",
            _user(),
            pipeline=pipeline,
            session_factory=_rollback_session_factory(snapshot, restore),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert devolution_ds.documents["D1"]["status"] == "pending"
    assert products.quantity == 5
    assert movements.created == []


@pytest.mark.asyncio
async def test_cancel_devolution_cross_branch_rolls_back_stock() -> None:
    invoice = _invoice(BRANCH_A)
    devolution = _devolution(BRANCH_A).model_copy(
        update={"returnedItems": [_sale_item()]}
    )
    devolution_ds = FakeDevolutionsDataSource(
        [devolution.model_dump()]
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    repository = _devolution_repository_for_rollback(
        devolution_ds, products, movements, invoice
    )
    pipeline = build_cancel_devolution_pipeline(
        devolutions_repo=repository,
        products_repo=products,  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
    )

    def snapshot() -> dict[str, Any]:
        return {
            "documents": deepcopy(devolution_ds.documents),
            "quantity": products.quantity,
            "created": list(movements.created),
            "batches": deepcopy(movements.batches),
        }

    def restore(state: dict[str, Any]) -> None:
        devolution_ds.documents = state["documents"]
        products.quantity = state["quantity"]
        movements.created = state["created"]
        movements.batches = state["batches"]

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await cancel_devolution(
            "D1",
            _user(),
            pipeline=pipeline,
            session_factory=_rollback_session_factory(snapshot, restore),
        )

    assert error.value.code == "BRANCH_MISMATCH"
    assert devolution_ds.documents["D1"]["status"] == "completed"
    assert products.quantity == 5
    assert movements.created == []


@pytest.mark.asyncio
async def test_cancel_receipt_cross_branch_does_not_revert_payments() -> None:
    datasource = FakeReceiptsDataSource(
        [_receipt(BRANCH_A).model_dump()]
    )
    repository = ReceiptsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        invoices_repo=FakeDevolutionsInvoicesRepository(_invoice(BRANCH_A)),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(BRANCH_B), pytest.raises(BusinessRuleException) as error:
        await repository.cancel_receipt("R1", _user(), "Motivo")

    assert error.value.code == "BRANCH_MISMATCH"
    assert datasource.cancelled == []
    assert datasource.documents["R1"]["cancellationReason"] != "Motivo"

@pytest.mark.asyncio
async def test_legacy_appointment_and_receipt_default_to_origin() -> None:
    appointment_doc = _appointment(BRANCH_A).model_dump()
    appointment_doc.pop("branchId")
    appointment_repo = AppointmentsRepository(  # type: ignore[arg-type]
        FakeAppointmentsDataSource([appointment_doc]),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(ORIGIN_BRANCH_ID):
        updated = await appointment_repo.update_appointment_by_id(
            "A1", UpdateAppointment(title="Legacy")
        )
    assert updated is not None

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as appt_err:
        await appointment_repo.update_appointment_by_id(
            "A1", UpdateAppointment(title="Otra")
        )
    assert appt_err.value.code == "BRANCH_MISMATCH"

    receipt_doc = _receipt(BRANCH_A).model_dump()
    receipt_doc.pop("branchId")
    receipt_repo = ReceiptsRepository(  # type: ignore[arg-type]
        FakeReceiptsDataSource([receipt_doc]),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    with _context(ORIGIN_BRANCH_ID):
        cancelled = await receipt_repo.mark_receipt_cancelled(
            "R1", _user(), "Legacy"
        )
    assert cancelled.cancelledAt is not None

    with _context(BRANCH_A), pytest.raises(BusinessRuleException) as rec_err:
        await receipt_repo.mark_receipt_cancelled("R1", _user(), "Otra")
    assert rec_err.value.code == "BRANCH_MISMATCH"

@pytest.mark.asyncio
async def test_complete_invoice_same_branch_still_mutates() -> None:
    invoice = _invoice(BRANCH_A).model_copy(update={"status": "draft"})
    invoice_ds = FakeInvoicesDataSource([invoice.model_dump()])
    invoices_repo = InvoicesRepository(  # type: ignore[arg-type]
        invoice_ds,  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    pipeline = build_complete_invoice_pipeline(
        invoices_repo=invoices_repo,
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        products_repo=products,  # type: ignore[arg-type]
        receipts_repo=EmptyReceiptsRepository(),  # type: ignore[arg-type]
        appointments_repo=SimpleNamespace(),  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
        bank_accounts_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )

    with _context(BRANCH_A):
        result = await complete_invoice(
            "I1",
            _user(),
            pipeline=pipeline,
            session_factory=_noop_session_factory(),
        )

    assert result.status == "completed"
    assert products.quantity == 4
    assert len(movements.created) == 1


@pytest.mark.asyncio
async def test_cancel_invoice_same_branch_still_mutates() -> None:
    invoice = _invoice(BRANCH_A)
    invoice_ds = FakeInvoicesDataSource([invoice.model_dump()])
    invoices_repo = InvoicesRepository(  # type: ignore[arg-type]
        invoice_ds,  # type: ignore[arg-type]
        clients_repo=FakeClientsRepository(),  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    products = FakeStockProductsRepository(5)
    movements = FakeRollbackMovementsRepository()
    pipeline = build_cancel_invoice_pipeline(
        invoices_repo=invoices_repo,
        products_repo=products,  # type: ignore[arg-type]
        receipts_repo=EmptyReceiptsRepository(),  # type: ignore[arg-type]
        appointments_repo=SimpleNamespace(),  # type: ignore[arg-type]
        product_movements_repo=movements,  # type: ignore[arg-type]
        cash_movements_repo=SimpleNamespace(),  # type: ignore[arg-type]
    )

    with _context(BRANCH_A):
        result = await cancel_invoice(
            "I1",
            _user(),
            pipeline=pipeline,
            session_factory=_noop_session_factory(),
        )

    assert result.status == "cancelled"
    assert products.quantity == 6
    assert len(movements.created) == 1
