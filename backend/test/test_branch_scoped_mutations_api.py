from collections.abc import Iterator
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.appointment_requests.appointment_requests_controller import (
    appointment_requests_controller,
)
from api.v1.appointments.appointments_controller import appointments_controller
from api.v1.cash_movements.cash_movements_controller import (
    cash_movements_controller,
)
from api.v1.devolutions.devolutions_controller import devolutions_controller
from api.v1.invoice_cancellation_requests.invoice_cancellation_requests_controller import (
    invoice_cancellation_requests_controller,
)
from api.v1.invoices.invoices_controller import invoices_controller
from api.v1.receipt_cancellation_requests.receipt_cancellation_requests_controller import (
    receipt_cancellation_requests_controller,
)
from api.v1.receipts.receipts_controller import receipts_controller
from appointment_business.core.branches import BranchResolver
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.appointment_requests import (
    AppointmentRequestInDb,
    AppointmentRequestsRepository,
)
from appointment_business.repos.v1.appointments import (
    AppointmentInDb,
    AppointmentsRepository,
    CreateAppointment,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementsRepository,
)
from appointment_business.repos.v1.devolutions import (
    DevolutionInDb,
    DevolutionsRepository,
)
from appointment_business.repos.v1.invoice_cancellation_requests import (
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
)
from appointment_business.repos.v1.invoices import InvoiceInDb, InvoicesRepository
from appointment_business.repos.v1.receipt_cancellation_requests import (
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    ReceiptInDb,
    ReceiptsRepository,
)
from appointment_business.repos.v1.users import UserInDb
from main import app
from middleware.depends import get_current_user

BRANCH_A = "BR-0001"
BRANCH_B = "BR-0002"
TENANT_HEADERS = {"X-Servin": "tenant-test", "X-Branch": BRANCH_B}


def _user() -> UserInDb:
    return UserInDb(
        id="0001",
        username="admin",
        fullName="Admin",
        password="hashed",
        role="admin",
        accessLevel=100,
        createdAt=1_700_000_000_000,
    )


def _client_info() -> dict[str, Any]:
    return {"id": "C1", "fullName": "Ana", "phone": "88888888"}


def _user_info() -> dict[str, Any]:
    return {"id": "0001", "username": "admin", "fullName": "Admin"}


def _appointment() -> AppointmentInDb:
    data = CreateAppointment(
        reason="Consulta",
        clientId="C1",
        clientName="Ana",
        clientPhone="88888888",
        assignedUserId="0001",
        assignedUserName="Admin",
        createdByUserId="0001",
        startAt=1_000,
        endAt=2_000,
    ).model_dump()
    data["branchId"] = BRANCH_A
    return AppointmentInDb(id="A1", createdAt=1, **data)


def _invoice() -> InvoiceInDb:
    return InvoiceInDb(
        id="I1",
        docNumber="FAC-000001",
        branchId=BRANCH_A,
        clientId="C1",
        clientInfo=_client_info(),
        createdBy=_user_info(),
        status="draft",
        total=1000,
        createdAt=1,
    )


def _devolution() -> DevolutionInDb:
    return DevolutionInDb(
        id="D1",
        docNumber="DEV-000001",
        branchId=BRANCH_A,
        clientId="C1",
        clientInfo=_client_info(),
        originalInvoiceId="I1",
        originalInvoiceDocNumber="FAC-000001",
        status="pending",
        createdBy=_user_info(),
        createdAt=1,
    )


def _cash_movement() -> CashMovementInDb:
    return CashMovementInDb(
        id="M1",
        docNumber="MOV-000001",
        branchId=BRANCH_A,
        type="in",
        amount=100,
        reason="Fondo",
        createdBy=_user_info(),
        createdAt=1,
    )


def _appointment_request() -> AppointmentRequestInDb:
    return AppointmentRequestInDb(
        id="AR1",
        branchId=BRANCH_A,
        requesterName="Ana",
        phone="88888888",
        reason="Consulta",
        createdAt=1,
    )


def _appointment_request() -> AppointmentRequestInDb:
    return AppointmentRequestInDb(
        id="AR1",
        branchId=BRANCH_A,
        requesterName="Ana",
        phone="88888888",
        reason="Consulta",
        createdAt=1,
    )


def _receipt() -> ReceiptInDb:
    return ReceiptInDb(
        id="R1",
        docNumber="REC-000001",
        branchId=BRANCH_A,
        clientId="C1",
        clientInfo=_client_info(),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId="I1",
                docNumber="FAC-000001",
                amountApplied=1000,
            )
        ],
        paymentMethod="cash",
        total=1000,
        createdBy=_user_info(),
        createdAt=1,
    )


def _invoice_cancellation_request() -> InvoiceCancellationRequestInDb:
    return InvoiceCancellationRequestInDb(
        id="ICR-1",
        docNumber="ANF-000001",
        branchId=BRANCH_A,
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


def _receipt_cancellation_request() -> ReceiptCancellationRequestInDb:
    return ReceiptCancellationRequestInDb(
        id="RCR-1",
        docNumber="ANR-000001",
        branchId=BRANCH_A,
        receiptId="R1",
        receiptDocNumber="REC-000001",
        receiptTotal=1000,
        receiptPaymentMethod="cash",
        clientId="C1",
        clientInfo=_client_info(),
        reason="Cobro duplicado",
        requestedBy=_user_info(),
        createdAt=1,
    )


class FakeBranchesRepository:
    def __init__(self) -> None:
        self.branch_ids = {BRANCH_A, BRANCH_B}

    async def get_branch_by_id(self, branch_id: str) -> Any:
        if branch_id in self.branch_ids:
            return SimpleNamespace(id=branch_id)
        return None


class FakeAppSettingsRepository:
    async def get_or_create_settings(self) -> AppSettingInDb:
        return AppSettingInDb(
            createdAt=1,
            enableBillingModule=True,
            enableProductsModule=True,
        )


class FakeCountersRepository:
    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        return SimpleNamespace(value=1)


class FakeAppointmentsDataSource:
    def __init__(self) -> None:
        self.documents = {"A1": _appointment().model_dump()}
        self.updated: list[dict[str, Any]] = []

    async def get_appointment_by_id(
        self, appointment_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(appointment_id)

    async def update_appointment_by_id(
        self,
        appointment_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_id)
        if document is None:
            return None
        document.update(deepcopy(data))
        self.updated.append(deepcopy(data))
        return deepcopy(document)

    async def delete_appointment_by_id(
        self, appointment_id: str
    ) -> dict[str, Any] | None:
        document = self.documents.get(appointment_id)
        if document is None:
            return None
        document["isDeleted"] = True
        return deepcopy(document)

    async def get_appointments_for_overlap(
        self, *args: Any, **kwargs: Any
    ) -> list[dict[str, Any]]:
        return []


class FakeInvoicesDataSource:
    def __init__(self) -> None:
        self.documents = {"I1": _invoice().model_dump()}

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
        return deepcopy(document)


class FakeDevolutionsDataSource:
    def __init__(self) -> None:
        self.documents = {"D1": _devolution().model_dump()}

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
        return deepcopy(document)


class FakeCashMovementsDataSource:
    def __init__(self) -> None:
        self.documents = {"M1": _cash_movement().model_dump()}
        self.deleted: list[str] = []

    async def get_cash_movement_by_id(
        self, movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        return self.documents.get(movement_id)

    async def update_cash_movement_by_id(
        self,
        movement_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(movement_id)
        if document is None:
            return None
        document.update(deepcopy(data))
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


class FakeAppointmentRequestsDataSource:
    def __init__(self) -> None:
        self.documents = {"AR1": _appointment_request().model_dump()}
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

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


class FakeReceiptsDataSource:
    def __init__(self) -> None:
        self.documents = {"R1": _receipt().model_dump()}
        self.cancelled: list[str] = []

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


class FakeCancellationRequestsDataSource:
    def __init__(self, document: dict[str, Any]) -> None:
        self.documents = {document["id"]: document}
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[str] = []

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


def _resolver() -> BranchResolver:
    return BranchResolver(FakeBranchesRepository())  # type: ignore[arg-type]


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


def test_appointment_patch_and_delete_reject_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        FakeAppointmentsDataSource(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(appointments_controller, "appointments_repo", repository)
    app.dependency_overrides[get_current_user] = _user

    patch = client.patch(
        "/api/v1/appointments/A1", json={"title": "Otra"}, headers=TENANT_HEADERS
    )
    empty_patch = client.patch(
        "/api/v1/appointments/A1", json={}, headers=TENANT_HEADERS
    )
    delete = client.delete("/api/v1/appointments/A1", headers=TENANT_HEADERS)

    assert patch.status_code == 400
    assert patch.json()["code"] == "BRANCH_MISMATCH"
    assert empty_patch.status_code == 400
    assert empty_patch.json()["code"] == "BRANCH_MISMATCH"
    assert delete.status_code == 400
    assert delete.json()["code"] == "BRANCH_MISMATCH"


def test_appointment_request_empty_patch_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        FakeAppointmentRequestsDataSource(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(
        appointment_requests_controller,
        "appointment_requests_repo",
        repository,
    )
    app.dependency_overrides[get_current_user] = _user

    response = client.patch(
        "/api/v1/appointment-requests/AR1", json={}, headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_MISMATCH"


def test_invoice_patch_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = InvoicesRepository(  # type: ignore[arg-type]
        FakeInvoicesDataSource(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(invoices_controller, "invoices_repo", repository)
    app.dependency_overrides[get_current_user] = _user

    response = client.patch(
        "/api/v1/invoices/I1", json={"description": "Otra"}, headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_MISMATCH"


def test_devolution_patch_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = DevolutionsRepository(  # type: ignore[arg-type]
        FakeDevolutionsDataSource(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(devolutions_controller, "devolutions_repo", repository)
    app.dependency_overrides[get_current_user] = _user

    response = client.patch(
        "/api/v1/devolutions/D1",
        json={"description": "Otra"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_MISMATCH"


def test_cash_movement_patch_and_delete_reject_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeCashMovementsDataSource()
    repository = CashMovementsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        app_settings_repo=FakeAppSettingsRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(cash_movements_controller, "cash_movements_repo", repository)
    app.dependency_overrides[get_current_user] = _user

    patch = client.patch(
        "/api/v1/cash-movements/M1", json={"reason": "Otra"}, headers=TENANT_HEADERS
    )
    delete = client.delete(
        "/api/v1/cash-movements/M1", headers=TENANT_HEADERS
    )

    assert patch.status_code == 400
    assert patch.json()["code"] == "BRANCH_MISMATCH"
    assert delete.status_code == 400
    assert delete.json()["code"] == "BRANCH_MISMATCH"
    assert datasource.deleted == []

def test_appointment_request_patch_and_delete_reject_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeAppointmentRequestsDataSource()
    repository = AppointmentRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(
        appointment_requests_controller,
        "appointment_requests_repo",
        repository,
    )
    app.dependency_overrides[get_current_user] = _user

    patch = client.patch(
        "/api/v1/appointment-requests/AR1",
        json={"reason": "Otra"},
        headers=TENANT_HEADERS,
    )
    delete = client.delete(
        "/api/v1/appointment-requests/AR1", headers=TENANT_HEADERS
    )

    assert patch.status_code == 400
    assert patch.json()["code"] == "BRANCH_MISMATCH"
    assert delete.status_code == 400
    assert delete.json()["code"] == "BRANCH_MISMATCH"
    assert datasource.updated == []
    assert datasource.deleted == []

    same_branch = {"X-Servin": "tenant-test", "X-Branch": BRANCH_A}
    allowed = client.patch(
        "/api/v1/appointment-requests/AR1",
        json={"reason": "Misma sucursal"},
        headers=same_branch,
    )
    assert allowed.status_code == 200
    assert datasource.documents["AR1"]["reason"] == "Misma sucursal"


def test_receipt_cancel_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeReceiptsDataSource()
    repository = ReceiptsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )

    async def cancel_use_case(
        receipt_id: str,
        current_user: UserInDb,
        reason: str,
        **_: Any,
    ) -> ReceiptInDb:
        return await repository.cancel_receipt(
            receipt_id, current_user, reason
        )

    monkeypatch.setattr(
        receipts_controller, "cancel_receipt_use_case", cancel_use_case
    )
    app.dependency_overrides[get_current_user] = _user

    response = client.post(
        "/api/v1/receipts/R1/cancel",
        json={"reason": "Motivo"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_MISMATCH"
    assert datasource.cancelled == []


def test_invoice_cancellation_request_review_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeCancellationRequestsDataSource(
        _invoice_cancellation_request().model_dump()
    )
    repository = InvoiceCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(
        invoice_cancellation_requests_controller, "requests_repo", repository
    )
    app.dependency_overrides[get_current_user] = _user

    reject = client.post(
        "/api/v1/invoice-cancellation-requests/ICR-1/reject",
        json={"reviewNotes": "Motivo"},
        headers=TENANT_HEADERS,
    )
    cancel = client.post(
        "/api/v1/invoice-cancellation-requests/ICR-1/cancel",
        headers=TENANT_HEADERS,
    )

    assert reject.status_code == 400
    assert reject.json()["code"] == "BRANCH_MISMATCH"
    assert cancel.status_code == 400
    assert cancel.json()["code"] == "BRANCH_MISMATCH"
    assert datasource.updated == []


def test_receipt_cancellation_request_review_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeCancellationRequestsDataSource(
        _receipt_cancellation_request().model_dump()
    )
    repository = ReceiptCancellationRequestsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        counters_repo=FakeCountersRepository(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(
        receipt_cancellation_requests_controller,
        "requests_repo",
        repository,
    )
    app.dependency_overrides[get_current_user] = _user

    reject = client.post(
        "/api/v1/receipt-cancellation-requests/RCR-1/reject",
        json={"reviewNotes": "Motivo"},
        headers=TENANT_HEADERS,
    )
    cancel = client.post(
        "/api/v1/receipt-cancellation-requests/RCR-1/cancel",
        headers=TENANT_HEADERS,
    )

    assert reject.status_code == 400
    assert reject.json()["code"] == "BRANCH_MISMATCH"
    assert cancel.status_code == 400
    assert cancel.json()["code"] == "BRANCH_MISMATCH"
    assert datasource.updated == []

def test_appointment_empty_patch_rejects_cross_branch(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        FakeAppointmentsDataSource(),  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(appointments_controller, "appointments_repo", repository)
    app.dependency_overrides[get_current_user] = _user

    response = client.patch(
        "/api/v1/appointments/A1", json={}, headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "BRANCH_MISMATCH"

def test_appointment_empty_patch_same_branch_is_noop(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    datasource = FakeAppointmentsDataSource()
    repository = AppointmentsRepository(  # type: ignore[arg-type]
        datasource,  # type: ignore[arg-type]
        branch_resolver=_resolver(),
    )
    monkeypatch.setattr(appointments_controller, "appointments_repo", repository)
    app.dependency_overrides[get_current_user] = _user
    before = deepcopy(datasource.documents["A1"])

    response = client.patch(
        "/api/v1/appointments/A1",
        json={},
        headers={"X-Servin": "tenant-test", "X-Branch": BRANCH_A},
    )

    assert response.status_code == 200
    assert datasource.updated == []
    assert datasource.documents["A1"] == before
