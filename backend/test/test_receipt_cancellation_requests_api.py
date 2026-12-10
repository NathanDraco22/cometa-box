from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.receipt_cancellation_requests.receipt_cancellation_requests_controller import (
    receipt_cancellation_requests_controller,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common import ClientInfo, UserInfo
from appointment_business.repos.v1.receipt_cancellation_requests import (
    ReceiptCancellationRequestInDb,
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


def _request_item(
    request_id: str = "req1",
    *,
    doc_number: str = "ANR-000001",
    status: str = "pending",
    requester_id: str = "staff1",
) -> ReceiptCancellationRequestInDb:
    return ReceiptCancellationRequestInDb(
        id=request_id,
        docNumber=doc_number,
        branchId="ORIGIN_BRANCH",
        receiptId="rec1",
        receiptDocNumber="REC-000001",
        receiptTotal=5000,
        receiptPaymentMethod="cash",
        clientId="c1",
        clientInfo=ClientInfo(
            id="c1", fullName="Ana Pérez", phone="555-0101"
        ),
        reason="Error en cobro",
        requestedBy=UserInfo(
            id=requester_id,
            username=f"user-{requester_id}",
            fullName="Staff Uno",
        ),
        status=status,  # type: ignore[arg-type]
        createdAt=1_700_000_000_000,
    )


class FakeRequestsRepository:
    def __init__(self, items: list[ReceiptCancellationRequestInDb]) -> None:
        self.items = {item.id: item for item in items}
        self.list_calls: list[dict[str, Any]] = []
        self.count_calls: list[str | None] = []

    async def get_receipt_cancellation_requests(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        receipt_id: str | None = None,
        requested_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ReceiptCancellationRequestInDb]:
        self.list_calls.append(
            {
                "branch_id": branch_id,
                "status": status,
                "receipt_id": receipt_id,
                "requested_by": requested_by,
                "start_date": start_date,
                "end_date": end_date,
                "limit": limit,
                "offset": offset,
            }
        )
        return list(self.items.values())

    async def count_pending(self, branch_id: str | None = None) -> int:
        self.count_calls.append(branch_id)
        return sum(
            1 for item in self.items.values() if item.status == "pending"
        )

    async def get_receipt_cancellation_request_by_id(
        self, request_id: str
    ) -> ReceiptCancellationRequestInDb | None:
        return self.items.get(request_id)


@pytest.fixture
def client_as() -> Iterator[Any]:
    original_repo = receipt_cancellation_requests_controller._requests_repo
    original_create = receipt_cancellation_requests_controller.create_request_use_case
    original_approve = receipt_cancellation_requests_controller.approve_request_use_case
    original_reject = receipt_cancellation_requests_controller.reject_request_use_case
    original_cancel = receipt_cancellation_requests_controller.cancel_request_use_case

    def _make(user: UserInDb) -> TestClient:
        app.dependency_overrides[get_current_user] = lambda: user
        return TestClient(app)

    yield _make

    app.dependency_overrides.clear()
    receipt_cancellation_requests_controller._requests_repo = original_repo
    receipt_cancellation_requests_controller.create_request_use_case = original_create
    receipt_cancellation_requests_controller.approve_request_use_case = original_approve
    receipt_cancellation_requests_controller.reject_request_use_case = original_reject
    receipt_cancellation_requests_controller.cancel_request_use_case = original_cancel


def test_requires_tenant_and_branch_headers(client_as: Any) -> None:
    client = client_as(_user("staff1", "Staff Uno", role="staff"))

    no_tenant = client.get("/api/v1/receipt-cancellation-requests")
    assert no_tenant.status_code == 400
    assert no_tenant.json()["code"] == "TENANT_REQUIRED"

    no_branch = client.get(
        "/api/v1/receipt-cancellation-requests",
        headers={"X-Servin": "tenant-test"},
    )
    assert no_branch.status_code == 400
    assert no_branch.json()["code"] == "BRANCH_REQUIRED"


def test_create_list_count_and_get_by_id(client_as: Any) -> None:
    staff = _user("staff1", "Staff Uno", role="staff")
    client = client_as(staff)
    item = _request_item()
    fake_repo = FakeRequestsRepository([item])
    receipt_cancellation_requests_controller.requests_repo = fake_repo  # type: ignore[assignment]

    async def fake_create(body: Any, current_user: UserInDb, **kwargs: Any) -> ReceiptCancellationRequestInDb:
        return item

    receipt_cancellation_requests_controller.create_request_use_case = fake_create

    created = client.post(
        "/api/v1/receipt-cancellation-requests",
        headers=TENANT_HEADERS,
        json={"receiptId": "rec1", "reason": "Error en cobro"},
    )
    assert created.status_code == 200
    assert created.json()["docNumber"] == "ANR-000001"

    listed = client.get(
        "/api/v1/receipt-cancellation-requests?branchId=ORIGIN_BRANCH&status=pending&limit=10&offset=0",
        headers=TENANT_HEADERS,
    )
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
    assert fake_repo.list_calls[0]["branch_id"] == "ORIGIN_BRANCH"
    assert fake_repo.list_calls[0]["status"] == "pending"

    count_res = client.get(
        "/api/v1/receipt-cancellation-requests/pending/count?branchId=ORIGIN_BRANCH",
        headers=TENANT_HEADERS,
    )
    assert count_res.status_code == 200
    assert count_res.json() == {"count": 1}
    assert fake_repo.count_calls == ["ORIGIN_BRANCH"]

    found = client.get(
        "/api/v1/receipt-cancellation-requests/req1",
        headers=TENANT_HEADERS,
    )
    assert found.status_code == 200
    assert found.json()["id"] == "req1"

    missing = client.get(
        "/api/v1/receipt-cancellation-requests/missing",
        headers=TENANT_HEADERS,
    )
    assert missing.status_code == 404
    assert missing.json()["code"] == "CANCELLATION_REQUEST_NOT_FOUND"


def test_approve_and_reject_require_admin_and_cancel_checks_owner(
    client_as: Any,
) -> None:
    staff = _user("staff1", "Staff Uno", role="staff")
    admin = _user("admin1", "Admin Uno", role="admin")
    item = _request_item()

    async def fake_approve(
        request_id: str, reviewer: UserInDb, review_notes: str, **kwargs: Any
    ) -> ReceiptCancellationRequestInDb:
        return item.model_copy(
            update={"status": "approved", "reviewNotes": review_notes}
        )

    async def fake_reject(
        request_id: str, reviewer: UserInDb, review_notes: str, **kwargs: Any
    ) -> ReceiptCancellationRequestInDb:
        return item.model_copy(
            update={"status": "rejected", "reviewNotes": review_notes}
        )

    async def fake_cancel(
        request_id: str, actor: UserInDb, **kwargs: Any
    ) -> ReceiptCancellationRequestInDb:
        if actor.id != item.requestedBy.id and actor.role != "admin":
            raise BusinessRuleException(
                "CANCELLATION_CANCEL_FORBIDDEN",
                "Solo quien creó la solicitud o un administrador puede cancelarla.",
            )
        return item.model_copy(update={"status": "cancelled"})

    receipt_cancellation_requests_controller.approve_request_use_case = fake_approve
    receipt_cancellation_requests_controller.reject_request_use_case = fake_reject
    receipt_cancellation_requests_controller.cancel_request_use_case = fake_cancel

    staff_client = client_as(staff)
    assert (
        staff_client.post(
            "/api/v1/receipt-cancellation-requests/req1/approve",
            headers=TENANT_HEADERS,
            json={"reviewNotes": "ok"},
        ).status_code
        == 403
    )
    assert (
        staff_client.post(
            "/api/v1/receipt-cancellation-requests/req1/reject",
            headers=TENANT_HEADERS,
            json={"reviewNotes": "No procede"},
        ).status_code
        == 403
    )

    own_cancel = staff_client.post(
        "/api/v1/receipt-cancellation-requests/req1/cancel",
        headers=TENANT_HEADERS,
    )
    assert own_cancel.status_code == 200
    assert own_cancel.json()["status"] == "cancelled"

    other_staff_client = client_as(_user("staff2", "Staff Dos", role="staff"))
    forbidden_cancel = other_staff_client.post(
        "/api/v1/receipt-cancellation-requests/req1/cancel",
        headers=TENANT_HEADERS,
    )
    assert forbidden_cancel.status_code == 400
    assert forbidden_cancel.json()["code"] == "CANCELLATION_CANCEL_FORBIDDEN"

    admin_client = client_as(admin)
    approved = admin_client.post(
        "/api/v1/receipt-cancellation-requests/req1/approve",
        headers=TENANT_HEADERS,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    rejected = admin_client.post(
        "/api/v1/receipt-cancellation-requests/req1/reject",
        headers=TENANT_HEADERS,
        json={"reviewNotes": "No procede anulación"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_create_propagates_domain_error_code(client_as: Any) -> None:
    client = client_as(_user("staff1", "Staff Uno", role="staff"))

    async def fake_create_error(
        body: Any, current_user: UserInDb, **kwargs: Any
    ) -> ReceiptCancellationRequestInDb:
        raise BusinessRuleException(
            "RECEIPT_CANCELLATIONS_DISABLED",
            "Las solicitudes de anulación de recibos están desactivadas en AppSettings.",
        )

    receipt_cancellation_requests_controller.create_request_use_case = (
        fake_create_error
    )
    res = client.post(
        "/api/v1/receipt-cancellation-requests",
        headers=TENANT_HEADERS,
        json={"receiptId": "rec1", "reason": "Error en cobro"},
    )
    assert res.status_code == 400
    assert res.json()["code"] == "RECEIPT_CANCELLATIONS_DISABLED"
