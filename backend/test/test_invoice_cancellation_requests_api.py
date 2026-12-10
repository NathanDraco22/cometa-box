from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.invoice_cancellation_requests.invoice_cancellation_requests_controller import (
    invoice_cancellation_requests_controller,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common import ClientInfo, UserInfo
from appointment_business.repos.v1.invoice_cancellation_requests import (
    ApproveCancellationRequestBody,
    CreateInvoiceCancellationRequest,
    InvoiceCancellationRequestInDb,
    RejectCancellationRequestBody,
)
from appointment_business.repos.v1.users import UserInDb
from main import app
from middleware.depends import get_current_user

TENANT_HEADERS = {"X-Servin": "tenant-test", "X-Branch": "ORIGIN_BRANCH"}


def _user(
    user_id: str,
    role: str = "staff",
) -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role=role,  # type: ignore[arg-type]
        accessLevel=100 if role == "admin" else 10,
        createdAt=1_700_000_000_000,
    )


def _request_doc(
    request_id: str = "req-1",
    *,
    doc_number: str = "ANF-000001",
    status: str = "pending",
    requested_by_id: str = "u-staff",
) -> InvoiceCancellationRequestInDb:
    return InvoiceCancellationRequestInDb(
        id=request_id,
        docNumber=doc_number,
        branchId="ORIGIN_BRANCH",
        invoiceId="inv-1",
        invoiceDocNumber="FAC-000001",
        invoiceTotal=10_000,
        invoicePaymentType="cash",
        invoiceStatus="completed",
        clientId="c-1",
        clientInfo=ClientInfo(
            id="c-1",
            fullName="Cliente Uno",
            phone="88887777",
            email="c1@example.com",
        ),
        reason="Error de cobro",
        requestedBy=UserInfo(
            id=requested_by_id,
            username=f"user-{requested_by_id}",
            fullName=f"User {requested_by_id}",
        ),
        status=status,  # type: ignore[arg-type]
        searchPrefixes=["anf", "fac"],
        createdAt=1_700_000_000_000,
    )


class FakeRequestsRepository:
    def __init__(self, items: list[InvoiceCancellationRequestInDb]) -> None:
        self.items = items
        self.get_calls: list[dict[str, Any]] = []
        self.count_calls: list[str | None] = []

    async def get_invoice_cancellation_requests(
        self, **kwargs: Any
    ) -> list[InvoiceCancellationRequestInDb]:
        self.get_calls.append(kwargs)
        return self.items

    async def count_pending(self, branch_id: str | None = None) -> int:
        self.count_calls.append(branch_id)
        return sum(1 for item in self.items if item.status == "pending")

    async def get_invoice_cancellation_request_by_id(
        self, request_id: str
    ) -> InvoiceCancellationRequestInDb | None:
        for item in self.items:
            if item.id == request_id:
                return item
        return None


@pytest.fixture
def client_with_staff() -> Iterator[TestClient]:
    staff = _user("u-staff", "staff")
    fake_repo = FakeRequestsRepository([_request_doc("req-1")])

    async def _fake_create(
        body: CreateInvoiceCancellationRequest,
        current_user: UserInDb,
        **_: Any,
    ) -> InvoiceCancellationRequestInDb:
        return _request_doc("req-new", requested_by_id=current_user.id)

    async def _fake_cancel(
        request_id: str,
        current_user: UserInDb,
        **_: Any,
    ) -> InvoiceCancellationRequestInDb:
        if request_id == "forbidden":
            raise BusinessRuleException(
                "CANCELLATION_CANCEL_FORBIDDEN",
                "Solo quien creó la solicitud o un administrador puede cancelarla.",
            )
        return _request_doc(request_id, status="cancelled")

    original_repo = invoice_cancellation_requests_controller.requests_repo
    original_create = invoice_cancellation_requests_controller.create_use_case
    original_cancel = invoice_cancellation_requests_controller.cancel_use_case

    invoice_cancellation_requests_controller.requests_repo = fake_repo  # type: ignore[assignment]
    invoice_cancellation_requests_controller.create_use_case = _fake_create
    invoice_cancellation_requests_controller.cancel_use_case = _fake_cancel
    app.dependency_overrides[get_current_user] = lambda: staff

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        invoice_cancellation_requests_controller.requests_repo = original_repo
        invoice_cancellation_requests_controller.create_use_case = original_create
        invoice_cancellation_requests_controller.cancel_use_case = original_cancel


@pytest.fixture
def client_with_admin() -> Iterator[TestClient]:
    admin = _user("u-admin", "admin")
    fake_repo = FakeRequestsRepository([_request_doc("req-1")])

    async def _fake_approve(
        request_id: str,
        current_user: UserInDb,
        body: ApproveCancellationRequestBody,
        **_: Any,
    ) -> InvoiceCancellationRequestInDb:
        doc = _request_doc(request_id, status="approved")
        doc.reviewNotes = body.reviewNotes
        return doc

    async def _fake_reject(
        request_id: str,
        current_user: UserInDb,
        body: RejectCancellationRequestBody,
        **_: Any,
    ) -> InvoiceCancellationRequestInDb:
        doc = _request_doc(request_id, status="rejected")
        doc.reviewNotes = body.reviewNotes
        return doc

    original_repo = invoice_cancellation_requests_controller.requests_repo
    original_approve = invoice_cancellation_requests_controller.approve_use_case
    original_reject = invoice_cancellation_requests_controller.reject_use_case

    invoice_cancellation_requests_controller.requests_repo = fake_repo  # type: ignore[assignment]
    invoice_cancellation_requests_controller.approve_use_case = _fake_approve
    invoice_cancellation_requests_controller.reject_use_case = _fake_reject
    app.dependency_overrides[get_current_user] = lambda: admin

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        invoice_cancellation_requests_controller.requests_repo = original_repo
        invoice_cancellation_requests_controller.approve_use_case = (
            original_approve
        )
        invoice_cancellation_requests_controller.reject_use_case = original_reject


def test_requires_tenant_and_branch_headers(
    client_with_staff: TestClient,
) -> None:
    res_no_tenant = client_with_staff.get("/api/v1/invoice-cancellation-requests")
    assert res_no_tenant.status_code == 400
    assert res_no_tenant.json()["code"] == "TENANT_REQUIRED"

    res_no_branch = client_with_staff.get(
        "/api/v1/invoice-cancellation-requests",
        headers={"X-Servin": "tenant-test"},
    )
    assert res_no_branch.status_code == 400
    assert res_no_branch.json()["code"] == "BRANCH_REQUIRED"


def test_staff_crud_list_count_and_cancel(
    client_with_staff: TestClient,
) -> None:
    create_res = client_with_staff.post(
        "/api/v1/invoice-cancellation-requests",
        json={"invoiceId": "inv-1", "reason": "Error de cobro"},
        headers=TENANT_HEADERS,
    )
    assert create_res.status_code == 200
    assert create_res.json()["docNumber"] == "ANF-000001"

    list_res = client_with_staff.get(
        "/api/v1/invoice-cancellation-requests?status=pending&branchId=ORIGIN_BRANCH",
        headers=TENANT_HEADERS,
    )
    assert list_res.status_code == 200
    assert list_res.json()["count"] == 1

    count_res = client_with_staff.get(
        "/api/v1/invoice-cancellation-requests/pending/count",
        headers=TENANT_HEADERS,
    )
    assert count_res.status_code == 200
    assert count_res.json() == {"count": 1}

    get_res = client_with_staff.get(
        "/api/v1/invoice-cancellation-requests/req-1",
        headers=TENANT_HEADERS,
    )
    assert get_res.status_code == 200
    assert get_res.json()["id"] == "req-1"

    missing_res = client_with_staff.get(
        "/api/v1/invoice-cancellation-requests/missing",
        headers=TENANT_HEADERS,
    )
    assert missing_res.status_code == 404
    assert missing_res.json()["code"] == "CANCELLATION_REQUEST_NOT_FOUND"

    cancel_res = client_with_staff.post(
        "/api/v1/invoice-cancellation-requests/req-1/cancel",
        headers=TENANT_HEADERS,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    forbid_cancel_res = client_with_staff.post(
        "/api/v1/invoice-cancellation-requests/forbidden/cancel",
        headers=TENANT_HEADERS,
    )
    assert forbid_cancel_res.status_code == 400
    assert forbid_cancel_res.json()["code"] == "CANCELLATION_CANCEL_FORBIDDEN"


def test_staff_cannot_approve_or_reject(
    client_with_staff: TestClient,
) -> None:
    approve_res = client_with_staff.post(
        "/api/v1/invoice-cancellation-requests/req-1/approve",
        json={"reviewNotes": "Intento staff"},
        headers=TENANT_HEADERS,
    )
    assert approve_res.status_code == 403

    reject_res = client_with_staff.post(
        "/api/v1/invoice-cancellation-requests/req-1/reject",
        json={"reviewNotes": "Intento staff"},
        headers=TENANT_HEADERS,
    )
    assert reject_res.status_code == 403


def test_admin_can_approve_and_reject(
    client_with_admin: TestClient,
) -> None:
    approve_res = client_with_admin.post(
        "/api/v1/invoice-cancellation-requests/req-1/approve",
        json={"reviewNotes": "Aprobado"},
        headers=TENANT_HEADERS,
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"
    assert approve_res.json()["reviewNotes"] == "Aprobado"

    reject_res = client_with_admin.post(
        "/api/v1/invoice-cancellation-requests/req-1/reject",
        json={"reviewNotes": "Rechazado por política"},
        headers=TENANT_HEADERS,
    )
    assert reject_res.status_code == 200
    assert reject_res.json()["status"] == "rejected"
    assert reject_res.json()["reviewNotes"] == "Rechazado por política"
