from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.receipts.receipts_controller import receipts_controller
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common import ClientInfo, UserInfo
from appointment_business.repos.v1.common.models import BankAccountSnapshot
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    ReceiptInDb,
    ReceiptPaymentMethodTotal,
    ReceiptTotals,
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


def _bank_snapshot() -> BankAccountSnapshot:
    return BankAccountSnapshot(
        id="ba-1",
        bankCode="HN_BAC",
        bankName="BAC Credomatic Honduras",
        accountName="BAC Ventas POS",
        holderName="Inversiones Neptuno S.A.",
        accountNumber="741234567",
    )


def _receipt(
    receipt_id: str = "r1",
    doc_number: str = "REC-000001",
    invoice_id: str = "inv1",
    payment_method: str = "cash",
    is_mixed_payment: bool = False,
    cancelled_at: int | None = None,
) -> ReceiptInDb:
    return ReceiptInDb(
        id=receipt_id,
        docNumber=doc_number,
        clientId="c1",
        clientInfo=ClientInfo(
            id="c1", fullName="Ana Pérez", phone="555-0101"
        ),
        appliedInvoices=[
            AppliedInvoice(
                invoiceId=invoice_id,
                docNumber="FAC-000001",
                amountApplied=100,
            )
        ],
        paymentMethod=payment_method,  # type: ignore[arg-type]
        paymentDetail=None,
        total=100,
        isMixedPayment=is_mixed_payment,
        createdBy=UserInfo(
            id="0001", username="admin", fullName="Admin"
        ),
        cancelledAt=cancelled_at,
        createdAt=1_700_000_000_000,
    )


class FakeReceiptsRepository:
    def __init__(self, receipts: list[ReceiptInDb]) -> None:
        self.receipts = receipts
        self.get_calls: list[dict[str, Any]] = []
        self.by_invoice_calls: list[str] = []
        self.totals_calls: list[dict[str, Any]] = []
        self.totals_by_method_calls: list[dict[str, Any]] = []
        self.get_by_doc_calls: list[str] = []
        self.get_by_id_calls: list[str] = []
        self.totals = ReceiptTotals(count=2, total=200)
        self.totals_by_method = [
            ReceiptPaymentMethodTotal(
                paymentMethod="cash", count=2, total=200
            )
        ]

    async def get_receipts(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[ReceiptInDb]:
        self.get_calls.append(
            {
                "client_id": client_id,
                "payment_method": payment_method,
                "is_mixed_payment": is_mixed_payment,
                "start_date": start_date,
                "end_date": end_date,
                "exclude_cancelled": exclude_cancelled,
                "limit": limit,
                "offset": offset,
            }
        )
        return self.receipts

    async def get_receipts_by_invoice(
        self, invoice_id: str
    ) -> list[ReceiptInDb]:
        self.by_invoice_calls.append(invoice_id)
        return [
            receipt
            for receipt in self.receipts
            if any(
                applied.invoiceId == invoice_id
                for applied in receipt.appliedInvoices
            )
        ]

    async def get_totals(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ) -> ReceiptTotals:
        self.totals_calls.append(
            {
                "client_id": client_id,
                "payment_method": payment_method,
                "is_mixed_payment": is_mixed_payment,
                "start_date": start_date,
                "end_date": end_date,
                "exclude_cancelled": exclude_cancelled,
            }
        )
        return self.totals

    async def get_totals_by_payment_method(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        payment_method: str | None = None,
        is_mixed_payment: bool | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
    ) -> list[ReceiptPaymentMethodTotal]:
        self.totals_by_method_calls.append(
            {
                "client_id": client_id,
                "payment_method": payment_method,
                "is_mixed_payment": is_mixed_payment,
                "start_date": start_date,
                "end_date": end_date,
                "exclude_cancelled": exclude_cancelled,
            }
        )
        return self.totals_by_method

    async def get_receipt_by_doc_number(
        self, doc_number: str
    ) -> ReceiptInDb | None:
        self.get_by_doc_calls.append(doc_number)
        for receipt in self.receipts:
            if receipt.docNumber == doc_number:
                return receipt
        return None

    async def get_receipt_by_id(
        self, receipt_id: str
    ) -> ReceiptInDb | None:
        self.get_by_id_calls.append(receipt_id)
        for receipt in self.receipts:
            if receipt.id == receipt_id:
                return receipt
        return None


class FakeUseCases:
    def __init__(self, receipt: ReceiptInDb) -> None:
        self.create_result = receipt
        self.cancel_result = receipt
        self.create_error: Exception | None = None
        self.cancel_error: Exception | None = None
        self.create_calls: list[dict[str, Any]] = []
        self.cancel_calls: list[dict[str, Any]] = []

    async def create(
        self, create, created_by, **kwargs: Any
    ) -> ReceiptInDb:
        self.create_calls.append(
            {
                "create": create,
                "created_by": created_by,
                "kwargs": kwargs,
            }
        )
        if self.create_error is not None:
            raise self.create_error
        return self.create_result

    async def cancel(
        self,
        receipt_id: str,
        cancelled_by: UserInDb,
        reason: str = "",
    ) -> ReceiptInDb:
        self.cancel_calls.append(
            {
                "receipt_id": receipt_id,
                "cancelled_by": cancelled_by,
                "reason": reason,
            }
        )
        if self.cancel_error is not None:
            raise self.cancel_error
        return self.cancel_result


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


@pytest.fixture
def repository(
    monkeypatch: pytest.MonkeyPatch,
) -> FakeReceiptsRepository:
    fake = FakeReceiptsRepository(
        [
            _receipt("r1", "REC-000001", "inv1"),
            _receipt("r2", "REC-000002", "inv1", payment_method="card"),
            _receipt("r3", "REC-000003", "inv1", payment_method="transfer"),
            _receipt("r4", "REC-000004", "inv2"),
        ]
    )
    monkeypatch.setattr(receipts_controller, "receipts_repo", fake)
    return fake


@pytest.fixture
def use_cases(monkeypatch: pytest.MonkeyPatch) -> FakeUseCases:
    fake = FakeUseCases(_receipt("r-new", "REC-999999"))
    monkeypatch.setattr(
        receipts_controller, "create_receipt_use_case", fake.create
    )
    monkeypatch.setattr(
        receipts_controller, "cancel_receipt_use_case", fake.cancel
    )
    return fake


def test_create_receipt_calls_use_case_with_current_user(
    client: TestClient,
    repository: FakeReceiptsRepository,
    use_cases: FakeUseCases,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/receipts",
        json={
            "clientId": "c1",
            "appliedInvoices": [
                {
                    "invoiceId": "inv1",
                    "docNumber": "FAC-000001",
                    "amountApplied": 100,
                }
            ],
            "paymentMethod": "cash",
            "total": 100,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["id"] == "r-new"
    assert len(use_cases.create_calls) == 1
    recorded = use_cases.create_calls[0]
    assert recorded["create"].clientId == "c1"
    assert recorded["created_by"].id == "0002"
    assert recorded["kwargs"]["receipts_repo"] is repository


def test_create_receipt_travels_bank_account_id(
    client: TestClient,
    repository: FakeReceiptsRepository,
    use_cases: FakeUseCases,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/receipts",
        json={
            "clientId": "c1",
            "appliedInvoices": [
                {
                    "invoiceId": "inv1",
                    "docNumber": "FAC-000001",
                    "amountApplied": 100,
                }
            ],
            "paymentMethod": "transfer",
            "bankReference": "REF-1",
            "bankAccountId": "ba-1",
            "total": 100,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    recorded = use_cases.create_calls[0]["create"]
    assert recorded.paymentMethod == "transfer"
    assert recorded.bankAccountId == "ba-1"


def test_create_receipt_response_exposes_bank_account_snapshot(
    client: TestClient,
    repository: FakeReceiptsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.create_result = _receipt(
        "r-new", "REC-999999", payment_method="transfer"
    ).model_copy(
        update={
            "bankAccountId": "ba-1",
            "bankAccountSnapshot": _bank_snapshot(),
        }
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/receipts",
        json={
            "clientId": "c1",
            "appliedInvoices": [
                {
                    "invoiceId": "inv1",
                    "docNumber": "FAC-000001",
                    "amountApplied": 100,
                }
            ],
            "paymentMethod": "transfer",
            "bankReference": "REF-1",
            "bankAccountId": "ba-1",
            "total": 100,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["bankAccountId"] == "ba-1"
    assert body["bankAccountSnapshot"]["accountName"] == "BAC Ventas POS"


def test_create_receipt_business_error_returns_400(
    client: TestClient,
    repository: FakeReceiptsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.create_error = BusinessRuleException(
        "PAYMENT_EXCEEDS_REMAINING", "El monto supera el saldo."
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/receipts",
        json={
            "clientId": "c1",
            "appliedInvoices": [],
            "paymentMethod": "cash",
            "total": 100,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "PAYMENT_EXCEEDS_REMAINING"


def test_get_receipts_passes_filters(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts",
        params={
            "clientId": "c1",
            "paymentMethod": "card",
            "isMixedPayment": "true",
            "startDate": 1_700_000_000_000,
            "endDate": 1_700_000_100_000,
            "excludeCancelled": "true",
            "limit": 5,
            "offset": 2,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 4
    assert len(body["data"]) == 4
    assert repository.get_calls == [
        {
            "client_id": "c1",
            "payment_method": "card",
            "is_mixed_payment": True,
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
            "exclude_cancelled": True,
            "limit": 5,
            "offset": 2,
        }
    ]


def test_get_receipts_by_invoice_paginates(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts/invoice/inv1",
        params={"limit": 2, "offset": 1},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert [receipt["id"] for receipt in body["data"]] == ["r2", "r3"]
    assert repository.by_invoice_calls == ["inv1"]


def test_get_receipt_totals(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts/totals",
        params={"clientId": "c1", "excludeCancelled": "true"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {"count": 2, "total": 200}
    assert repository.totals_calls == [
        {
            "client_id": "c1",
            "payment_method": None,
            "is_mixed_payment": None,
            "start_date": None,
            "end_date": None,
            "exclude_cancelled": True,
        }
    ]


def test_get_receipt_totals_by_payment_method(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts/totals/by-payment-method",
        params={"paymentMethod": "cash"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == [
        {"paymentMethod": "cash", "count": 2, "total": 200}
    ]
    assert repository.totals_by_method_calls == [
        {
            "client_id": None,
            "payment_method": "cash",
            "is_mixed_payment": None,
            "start_date": None,
            "end_date": None,
            "exclude_cancelled": False,
        }
    ]


def test_get_receipt_by_doc_number(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts/doc/REC-000002", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "r2"
    assert repository.get_by_doc_calls == ["REC-000002"]


def test_get_receipt_by_id_missing_returns_404(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "RECEIPT_NOT_FOUND"


def test_cancel_receipt_calls_use_case(
    client: TestClient,
    repository: FakeReceiptsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.cancel_result = _receipt(
        "r1", "REC-000001", cancelled_at=1_700_000_500_000
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/receipts/r1/cancel",
        json={"reason": "Error de cobro"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["cancelledAt"] == 1_700_000_500_000
    assert len(use_cases.cancel_calls) == 1
    recorded = use_cases.cancel_calls[0]
    assert recorded["receipt_id"] == "r1"
    assert recorded["reason"] == "Error de cobro"
    assert recorded["cancelled_by"].id == "0001"


def test_cancel_receipt_requires_admin(
    client: TestClient, use_cases: FakeUseCases
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/receipts/r1/cancel",
        json={"reason": "Error de cobro"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert use_cases.cancel_calls == []


def test_get_receipts_requires_authentication(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    response = client.get("/api/v1/receipts", headers=TENANT_HEADERS)

    assert response.status_code == 401
    assert repository.get_calls == []


def test_get_receipts_rejects_invalid_payment_method(
    client: TestClient, repository: FakeReceiptsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/receipts",
        params={"paymentMethod": "bitcoin"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.get_calls == []
