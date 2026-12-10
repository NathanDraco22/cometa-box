from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.invoices.invoices_controller import invoices_controller
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common import ClientInfo, UserInfo
from appointment_business.repos.v1.common.models import BankAccountSnapshot
from appointment_business.repos.v1.invoices import (
    FinancialStatus,
    InvoiceInDb,
    InvoicePaymentTypeTotal,
    InvoiceStatus,
    InvoiceTotals,
    ProductSalesSummary,
    ProductSalesTotal,
    UpdateInvoice,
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


def _invoice(
    invoice_id: str = "i1",
    doc_number: str = "FAC-000001",
    status: InvoiceStatus = "draft",
    financial_status: FinancialStatus = "pending",
) -> InvoiceInDb:
    return InvoiceInDb(
        id=invoice_id,
        docNumber=doc_number,
        clientId="c1",
        clientInfo=ClientInfo(
            id="c1", fullName="Ana Pérez", phone="555-0101"
        ),
        createdBy=UserInfo(
            id="0001", username="admin", fullName="Admin"
        ),
        saleItems=[],
        status=status,
        financialStatus=financial_status,
        paymentType="cash",
        subTotal=0,
        totalIva=0,
        totalCost=0,
        total=0,
        amountPaid=0,
        createdAt=1_700_000_000_000,
    )


class FakeInvoicesRepository:
    def __init__(self, invoices: list[InvoiceInDb]) -> None:
        self.invoices = invoices
        self.get_calls: list[dict[str, Any]] = []
        self.get_by_id_calls: list[str] = []
        self.get_by_doc_number_calls: list[str] = []
        self.by_client_calls: list[tuple[str, int | None, int]] = []
        self.pending_calls: list[tuple[str, int | None, int]] = []
        self.update_calls: list[tuple[str, UpdateInvoice]] = []
        self.totals_calls: list[dict[str, Any]] = []
        self.totals_by_type_calls: list[dict[str, Any]] = []
        self.product_sales_calls: list[int] = []
        self.by_product_calls: list[tuple[str, int | None, int]] = []
        self.product_sales_total_calls: list[str] = []
        self.totals = InvoiceTotals(
            count=2,
            total=1000,
            totalCost=400,
            amountPaid=500,
            totalRemaining=500,
        )
        self.totals_by_type = [
            InvoicePaymentTypeTotal(paymentType="cash", count=2, total=1000)
        ]
        self.product_sales = [
            ProductSalesSummary(
                productId="p1",
                name="Crema",
                quantity=2,
                total=300,
                totalCost=100,
            )
        ]
        self.product_sales_total = ProductSalesTotal(
            productId="p1",
            name="Crema",
            quantity=2,
            total=300,
            totalCost=100,
        )

    async def get_invoices(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        self.get_calls.append(
            {
                "status": status,
                "financial_status": financial_status,
                "client_id": client_id,
                "appointment_id": appointment_id,
                "payment_type": payment_type,
                "start_date": start_date,
                "end_date": end_date,
                "by_paid_at": by_paid_at,
                "exclude_cancelled": exclude_cancelled,
                "limit": limit,
                "offset": offset,
            }
        )
        return self.invoices

    async def get_invoice_by_id(
        self, invoice_id: str
    ) -> InvoiceInDb | None:
        self.get_by_id_calls.append(invoice_id)
        for invoice in self.invoices:
            if invoice.id == invoice_id:
                return invoice
        return None

    async def get_invoice_by_doc_number(
        self, doc_number: str
    ) -> InvoiceInDb | None:
        self.get_by_doc_number_calls.append(doc_number)
        for invoice in self.invoices:
            if invoice.docNumber == doc_number:
                return invoice
        return None

    async def get_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        self.by_client_calls.append((client_id, limit, offset))
        return [
            invoice
            for invoice in self.invoices
            if invoice.clientId == client_id
        ]

    async def get_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        self.pending_calls.append((client_id, limit, offset))
        return [
            invoice
            for invoice in self.invoices
            if invoice.clientId == client_id
            and invoice.financialStatus != "paid"
        ]

    async def update_invoice_by_id(
        self, invoice_id: str, body: UpdateInvoice
    ) -> InvoiceInDb | None:
        self.update_calls.append((invoice_id, body))
        for invoice in self.invoices:
            if invoice.id == invoice_id:
                data = invoice.model_dump()
                data.update(body.model_dump(exclude_unset=True))
                return InvoiceInDb.model_validate(data)
        return None

    async def get_totals(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> InvoiceTotals:
        self.totals_calls.append(
            {
                "status": status,
                "financial_status": financial_status,
                "client_id": client_id,
                "appointment_id": appointment_id,
                "payment_type": payment_type,
                "start_date": start_date,
                "end_date": end_date,
                "by_paid_at": by_paid_at,
                "exclude_cancelled": exclude_cancelled,
            }
        )
        return self.totals

    async def get_totals_by_payment_type(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> list[InvoicePaymentTypeTotal]:
        self.totals_by_type_calls.append(
            {
                "status": status,
                "financial_status": financial_status,
                "client_id": client_id,
                "appointment_id": appointment_id,
                "payment_type": payment_type,
                "start_date": start_date,
                "end_date": end_date,
                "by_paid_at": by_paid_at,
                "exclude_cancelled": exclude_cancelled,
            }
        )
        return self.totals_by_type

    async def get_product_sales(
        self, branch_id: str | None = None, limit: int = 50
    ) -> list[ProductSalesSummary]:
        self.product_sales_calls.append(limit)
        return self.product_sales

    async def get_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        self.by_product_calls.append((product_id, limit, offset))
        return self.invoices

    async def get_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ) -> ProductSalesTotal:
        self.product_sales_total_calls.append(product_id)
        return self.product_sales_total


class FakeUseCases:
    def __init__(self, invoice: InvoiceInDb) -> None:
        self.create_result = invoice
        self.complete_result = invoice
        self.cancel_result = invoice
        self.complete_error: Exception | None = None
        self.cancel_error: Exception | None = None
        self.create_calls: list[dict[str, Any]] = []
        self.complete_calls: list[dict[str, Any]] = []
        self.cancel_calls: list[dict[str, Any]] = []

    async def create(
        self, create, created_by, **kwargs: Any
    ) -> InvoiceInDb:
        self.create_calls.append(
            {
                "create": create,
                "created_by": created_by,
                "kwargs": kwargs,
            }
        )
        return self.create_result

    async def complete(
        self, invoice_id: str, completed_by: UserInDb
    ) -> InvoiceInDb:
        self.complete_calls.append(
            {"invoice_id": invoice_id, "completed_by": completed_by}
        )
        if self.complete_error is not None:
            raise self.complete_error
        return self.complete_result

    async def cancel(
        self,
        invoice_id: str,
        cancelled_by: UserInDb,
        reason: str | None = None,
    ) -> InvoiceInDb:
        self.cancel_calls.append(
            {
                "invoice_id": invoice_id,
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
) -> FakeInvoicesRepository:
    fake = FakeInvoicesRepository(
        [
            _invoice("i1", "FAC-000001"),
            _invoice(
                "i2", "FAC-000002", status="completed", financial_status="paid"
            ),
        ]
    )
    monkeypatch.setattr(invoices_controller, "invoices_repo", fake)
    return fake


@pytest.fixture
def use_cases(monkeypatch: pytest.MonkeyPatch) -> FakeUseCases:
    fake = FakeUseCases(_invoice("i-new", "FAC-999999"))
    monkeypatch.setattr(
        invoices_controller, "create_invoice_use_case", fake.create
    )
    monkeypatch.setattr(
        invoices_controller, "complete_invoice_use_case", fake.complete
    )
    monkeypatch.setattr(
        invoices_controller, "cancel_invoice_use_case", fake.cancel
    )
    return fake


def test_create_invoice_calls_use_case_with_current_user(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices",
        json={"clientId": "c1", "saleItems": [], "status": "draft"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["id"] == "i-new"
    assert response.json()["docNumber"] == "FAC-999999"
    assert len(use_cases.create_calls) == 1
    recorded = use_cases.create_calls[0]
    assert recorded["create"].clientId == "c1"
    assert recorded["created_by"].id == "0001"
    assert recorded["kwargs"]["invoices_repo"] is repository


def test_create_completed_invoice_returns_completed_invoice(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.create_result = _invoice(
        "i-new", "FAC-999999", status="completed", financial_status="paid"
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices",
        json={"clientId": "c1", "saleItems": [], "status": "completed"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["financialStatus"] == "paid"
    assert len(use_cases.create_calls) == 1
    assert use_cases.create_calls[0]["create"].status == "completed"


def test_create_invoice_travels_bank_account_id(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices",
        json={
            "clientId": "c1",
            "saleItems": [],
            "status": "draft",
            "paymentType": "transfer",
            "bankReference": "REF-1",
            "bankAccountId": "ba-1",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    recorded = use_cases.create_calls[0]["create"]
    assert recorded.paymentType == "transfer"
    assert recorded.bankAccountId == "ba-1"


def test_create_invoice_response_exposes_bank_account_snapshot(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.create_result = _invoice(
        "i-new", "FAC-999999", status="completed", financial_status="paid"
    ).model_copy(
        update={
            "paymentType": "transfer",
            "bankAccountId": "ba-1",
            "bankAccountSnapshot": _bank_snapshot(),
        }
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices",
        json={
            "clientId": "c1",
            "saleItems": [],
            "status": "completed",
            "paymentType": "transfer",
            "bankReference": "REF-1",
            "bankAccountId": "ba-1",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["bankAccountId"] == "ba-1"
    assert body["bankAccountSnapshot"]["bankName"] == (
        "BAC Credomatic Honduras"
    )
    assert body["bankAccountSnapshot"]["accountNumber"] == "741234567"


def test_get_invoices_passes_filters(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices",
        params={
            "status": "draft",
            "financialStatus": "paid",
            "clientId": "c1",
            "appointmentId": "a1",
            "paymentType": "cash",
            "startDate": 1_700_000_000_000,
            "endDate": 1_700_000_100_000,
            "byPaidAt": "true",
            "excludeCancelled": "true",
            "limit": 5,
            "offset": 2,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["data"]) == 2
    assert repository.get_calls == [
        {
            "status": "draft",
            "financial_status": "paid",
            "client_id": "c1",
            "appointment_id": "a1",
            "payment_type": "cash",
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
            "by_paid_at": True,
            "exclude_cancelled": True,
            "limit": 5,
            "offset": 2,
        }
    ]


def test_get_invoice_by_doc_number_returns_invoice(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/doc/FAC-000001", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "i1"
    assert repository.get_by_doc_number_calls == ["FAC-000001"]


def test_get_invoice_by_doc_number_missing_returns_404(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/doc/FAC-000999", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "INVOICE_NOT_FOUND"


def test_get_invoices_by_client_and_pending(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    by_client = client.get(
        "/api/v1/invoices/client/c1",
        params={"limit": 3, "offset": 1},
        headers=TENANT_HEADERS,
    )
    pending = client.get(
        "/api/v1/invoices/pending/c1",
        params={"limit": 2, "offset": 0},
        headers=TENANT_HEADERS,
    )

    assert by_client.status_code == 200
    assert by_client.json()["count"] == 2
    assert pending.status_code == 200
    assert pending.json()["count"] == 1
    assert pending.json()["data"][0]["id"] == "i1"
    assert repository.by_client_calls == [("c1", 3, 1)]
    assert repository.pending_calls == [("c1", 2, 0)]


def test_get_invoice_by_id_returns_invoice(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/i2", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "i2"
    assert repository.get_by_id_calls == ["i2"]


def test_get_invoice_by_id_missing_returns_404(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "INVOICE_NOT_FOUND"


def test_update_invoice_by_id(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/invoices/i1",
        json={"description": "Actualizada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Actualizada"
    assert len(repository.update_calls) == 1
    assert repository.update_calls[0][0] == "i1"
    assert repository.update_calls[0][1].description == "Actualizada"


def test_update_invoice_missing_returns_404(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.patch(
        "/api/v1/invoices/unknown",
        json={"description": "Nada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 404
    assert response.json()["code"] == "INVOICE_NOT_FOUND"


def test_complete_invoice_calls_use_case(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.complete_result = _invoice(
        "i1", "FAC-000001", status="completed", financial_status="paid"
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices/i1/complete", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert len(use_cases.complete_calls) == 1
    assert use_cases.complete_calls[0]["invoice_id"] == "i1"
    assert use_cases.complete_calls[0]["completed_by"].id == "0001"


def test_complete_invoice_business_error_returns_400(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.complete_error = BusinessRuleException(
        "INSUFFICIENT_STOCK", "No hay stock suficiente."
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices/i1/complete", headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "INSUFFICIENT_STOCK"


def test_cancel_invoice_passes_reason_and_current_user(
    client: TestClient,
    repository: FakeInvoicesRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.cancel_result = _invoice(
        "i1", "FAC-000001", status="cancelled", financial_status="pending"
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/invoices/i1/cancel",
        json={"reason": "Cliente desistió"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert len(use_cases.cancel_calls) == 1
    recorded = use_cases.cancel_calls[0]
    assert recorded["invoice_id"] == "i1"
    assert recorded["reason"] == "Cliente desistió"
    assert recorded["cancelled_by"].id == "0001"


def test_get_invoices_requires_authentication(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    response = client.get(
        "/api/v1/invoices", headers=TENANT_HEADERS
    )

    assert response.status_code == 401
    assert repository.get_calls == []


def test_get_invoices_rejects_invalid_status(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices",
        params={"status": "invalid"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.get_calls == []


def test_get_invoices_rejects_invalid_payment_type(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices",
        params={"paymentType": "bitcoin"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.get_calls == []


def test_get_invoice_totals(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/totals",
        params={
            "status": "completed",
            "financialStatus": "paid",
            "clientId": "c1",
            "appointmentId": "a1",
            "paymentType": "cash",
            "startDate": 1_700_000_000_000,
            "endDate": 1_700_000_100_000,
            "byPaidAt": "true",
            "excludeCancelled": "true",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "count": 2,
        "total": 1000,
        "totalCost": 400,
        "amountPaid": 500,
        "totalRemaining": 500,
    }
    assert repository.totals_calls == [
        {
            "status": "completed",
            "financial_status": "paid",
            "client_id": "c1",
            "appointment_id": "a1",
            "payment_type": "cash",
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
            "by_paid_at": True,
            "exclude_cancelled": True,
        }
    ]


def test_get_invoice_totals_by_payment_type(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/totals/by-payment-type",
        params={"excludeCancelled": "true"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == [
        {"paymentType": "cash", "count": 2, "total": 1000}
    ]
    assert repository.totals_by_type_calls == [
        {
            "status": None,
            "financial_status": None,
            "client_id": None,
            "appointment_id": None,
            "payment_type": None,
            "start_date": None,
            "end_date": None,
            "by_paid_at": False,
            "exclude_cancelled": True,
        }
    ]


def test_get_product_sales_uses_default_and_custom_limit(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    default_response = client.get(
        "/api/v1/invoices/product-sales", headers=TENANT_HEADERS
    )
    custom_response = client.get(
        "/api/v1/invoices/product-sales",
        params={"limit": 5},
        headers=TENANT_HEADERS,
    )
    invalid_response = client.get(
        "/api/v1/invoices/product-sales",
        params={"limit": 0},
        headers=TENANT_HEADERS,
    )

    assert default_response.status_code == 200
    assert default_response.json() == [
        {
            "productId": "p1",
            "name": "Crema",
            "quantity": 2,
            "total": 300,
            "totalCost": 100,
        }
    ]
    assert custom_response.status_code == 200
    assert invalid_response.status_code == 422
    assert repository.product_sales_calls == [50, 5]


def test_get_invoices_by_product(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/by-product/p1",
        params={"limit": 3, "offset": 1},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert [invoice["id"] for invoice in response.json()["data"]] == [
        "i1",
        "i2",
    ]
    assert repository.by_product_calls == [("p1", 3, 1)]


def test_get_product_sales_total(
    client: TestClient, repository: FakeInvoicesRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/invoices/by-product/p1/totals", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["productId"] == "p1"
    assert response.json()["total"] == 300
    assert repository.product_sales_total_calls == ["p1"]
