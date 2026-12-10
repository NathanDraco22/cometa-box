from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.devolutions.devolutions_controller import devolutions_controller
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.common import ClientInfo, UserInfo
from appointment_business.repos.v1.devolutions import (
    DevolutionInDb,
    DevolutionStatus,
    UpdateDevolution,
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


def _devolution(
    devolution_id: str = "d1",
    doc_number: str = "DEV-000001",
    status: DevolutionStatus = "pending",
    invoice_id: str = "inv1",
    description: str = "",
) -> DevolutionInDb:
    return DevolutionInDb(
        id=devolution_id,
        docNumber=doc_number,
        clientId="c1",
        clientInfo=ClientInfo(
            id="c1", fullName="Ana Pérez", phone="555-0101"
        ),
        originalInvoiceId=invoice_id,
        originalInvoiceDocNumber="FAC-000001",
        returnedItems=[],
        description=description,
        status=status,
        totalCost=0,
        total=0,
        createdBy=UserInfo(
            id="0001", username="admin", fullName="Admin"
        ),
        createdAt=1_700_000_000_000,
    )


class FakeDevolutionsRepository:
    def __init__(self, devolutions: list[DevolutionInDb]) -> None:
        self.devolutions = devolutions
        self.get_calls: list[dict[str, Any]] = []
        self.by_invoice_calls: list[str] = []
        self.get_by_doc_calls: list[str] = []
        self.get_by_id_calls: list[str] = []
        self.update_calls: list[tuple[str, UpdateDevolution]] = []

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
    ) -> list[DevolutionInDb]:
        self.get_calls.append(
            {
                "client_id": client_id,
                "original_invoice_id": original_invoice_id,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "exclude_cancelled": exclude_cancelled,
                "limit": limit,
                "offset": offset,
            }
        )
        return self.devolutions

    async def get_devolutions_by_invoice(
        self, invoice_id: str
    ) -> list[DevolutionInDb]:
        self.by_invoice_calls.append(invoice_id)
        return [
            devolution
            for devolution in self.devolutions
            if devolution.originalInvoiceId == invoice_id
        ]

    async def get_devolution_by_doc_number(
        self, doc_number: str
    ) -> DevolutionInDb | None:
        self.get_by_doc_calls.append(doc_number)
        for devolution in self.devolutions:
            if devolution.docNumber == doc_number:
                return devolution
        return None

    async def get_devolution_by_id(
        self, devolution_id: str
    ) -> DevolutionInDb | None:
        self.get_by_id_calls.append(devolution_id)
        for devolution in self.devolutions:
            if devolution.id == devolution_id:
                return devolution
        return None

    async def update_devolution(
        self, devolution_id: str, body: UpdateDevolution
    ) -> DevolutionInDb:
        self.update_calls.append((devolution_id, body))
        for devolution in self.devolutions:
            if devolution.id != devolution_id:
                continue
            if devolution.status != "pending":
                raise BusinessRuleException(
                    "DEVOLUTION_NOT_PENDING",
                    "Solo las devoluciones pendientes pueden editarse.",
                )
            data = devolution.model_dump()
            data.update(body.model_dump(exclude_unset=True))
            return DevolutionInDb.model_validate(data)
        raise BusinessRuleException(
            "DEVOLUTION_NOT_FOUND", "No existe la devolución."
        )


class FakeUseCases:
    def __init__(self, devolution: DevolutionInDb) -> None:
        self.create_result = devolution
        self.complete_result = devolution
        self.cancel_result = devolution
        self.complete_error: Exception | None = None
        self.cancel_error: Exception | None = None
        self.create_calls: list[dict[str, Any]] = []
        self.complete_calls: list[dict[str, Any]] = []
        self.cancel_calls: list[dict[str, Any]] = []

    async def create(
        self, create, created_by, **kwargs: Any
    ) -> DevolutionInDb:
        self.create_calls.append(
            {
                "create": create,
                "created_by": created_by,
                "kwargs": kwargs,
            }
        )
        return self.create_result

    async def complete(
        self, devolution_id: str, completed_by: UserInDb
    ) -> DevolutionInDb:
        self.complete_calls.append(
            {
                "devolution_id": devolution_id,
                "completed_by": completed_by,
            }
        )
        if self.complete_error is not None:
            raise self.complete_error
        return self.complete_result

    async def cancel(
        self,
        devolution_id: str,
        cancelled_by: UserInDb,
        reason: str | None = None,
    ) -> DevolutionInDb:
        self.cancel_calls.append(
            {
                "devolution_id": devolution_id,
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
) -> FakeDevolutionsRepository:
    fake = FakeDevolutionsRepository(
        [
            _devolution("d1", "DEV-000001", "pending", "inv1"),
            _devolution("d2", "DEV-000002", "completed", "inv1"),
            _devolution("d3", "DEV-000003", "cancelled", "inv2"),
        ]
    )
    monkeypatch.setattr(devolutions_controller, "devolutions_repo", fake)
    return fake


@pytest.fixture
def use_cases(monkeypatch: pytest.MonkeyPatch) -> FakeUseCases:
    fake = FakeUseCases(_devolution("d-new", "DEV-999999"))
    monkeypatch.setattr(
        devolutions_controller, "create_devolution_use_case", fake.create
    )
    monkeypatch.setattr(
        devolutions_controller, "complete_devolution_use_case", fake.complete
    )
    monkeypatch.setattr(
        devolutions_controller, "cancel_devolution_use_case", fake.cancel
    )
    return fake


@pytest.mark.parametrize("status", ["pending", "completed"])
def test_create_devolution_calls_use_case(
    client: TestClient,
    repository: FakeDevolutionsRepository,
    use_cases: FakeUseCases,
    status: DevolutionStatus,
) -> None:
    use_cases.create_result = _devolution(
        "d-new", "DEV-999999", status
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/devolutions",
        json={
            "clientId": "c1",
            "originalInvoiceId": "inv1",
            "returnedItems": [],
            "status": status,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == status
    assert len(use_cases.create_calls) == 1
    recorded = use_cases.create_calls[0]
    assert recorded["create"].originalInvoiceId == "inv1"
    assert recorded["created_by"].id == "0002"
    assert recorded["kwargs"]["devolutions_repo"] is repository


def test_get_devolutions_passes_filters(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/devolutions",
        params={
            "clientId": "c1",
            "originalInvoiceId": "inv1",
            "status": "pending",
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
    assert body["count"] == 3
    assert repository.get_calls == [
        {
            "client_id": "c1",
            "original_invoice_id": "inv1",
            "status": "pending",
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
            "exclude_cancelled": True,
            "limit": 5,
            "offset": 2,
        }
    ]


def test_get_devolutions_by_invoice_paginates(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/devolutions/invoice/inv1",
        params={"limit": 1, "offset": 1},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert [item["id"] for item in body["data"]] == ["d2"]
    assert repository.by_invoice_calls == ["inv1"]


def test_get_devolution_by_doc_number(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/devolutions/doc/DEV-000002", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "d2"
    assert repository.get_by_doc_calls == ["DEV-000002"]


def test_get_devolution_by_id_missing_returns_404(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/devolutions/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "DEVOLUTION_NOT_FOUND"


def test_patch_pending_devolution_updates_description(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.patch(
        "/api/v1/devolutions/d1",
        json={"description": "Actualizada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Actualizada"
    assert len(repository.update_calls) == 1
    assert repository.update_calls[0][0] == "d1"
    assert repository.update_calls[0][1].description == "Actualizada"


def test_patch_non_pending_devolution_returns_400(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.patch(
        "/api/v1/devolutions/d2",
        json={"description": "No permitida"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "DEVOLUTION_NOT_PENDING"


def test_complete_devolution_calls_use_case(
    client: TestClient,
    repository: FakeDevolutionsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.complete_result = _devolution(
        "d1", "DEV-000001", "completed"
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/devolutions/d1/complete", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert len(use_cases.complete_calls) == 1
    assert use_cases.complete_calls[0]["devolution_id"] == "d1"
    assert use_cases.complete_calls[0]["completed_by"].id == "0002"


def test_complete_devolution_business_error_returns_400(
    client: TestClient,
    repository: FakeDevolutionsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.complete_error = BusinessRuleException(
        "DEVOLUTION_QTY_EXCEEDS_SOLD", "Cantidad inválida."
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/devolutions/d1/complete", headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "DEVOLUTION_QTY_EXCEEDS_SOLD"


def test_cancel_devolution_requires_admin_and_passes_reason(
    client: TestClient,
    repository: FakeDevolutionsRepository,
    use_cases: FakeUseCases,
) -> None:
    use_cases.cancel_result = _devolution(
        "d1", "DEV-000001", "cancelled"
    )
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0001", "Admin", role="admin"
    )

    response = client.post(
        "/api/v1/devolutions/d1/cancel",
        json={"reason": "Cliente desistió"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert len(use_cases.cancel_calls) == 1
    recorded = use_cases.cancel_calls[0]
    assert recorded["devolution_id"] == "d1"
    assert recorded["reason"] == "Cliente desistió"
    assert recorded["cancelled_by"].id == "0001"


def test_cancel_devolution_forbidden_for_staff(
    client: TestClient, use_cases: FakeUseCases
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.post(
        "/api/v1/devolutions/d1/cancel",
        json={"reason": "Sin permiso"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert use_cases.cancel_calls == []


def test_get_devolutions_requires_authentication(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    response = client.get("/api/v1/devolutions", headers=TENANT_HEADERS)

    assert response.status_code == 401
    assert repository.get_calls == []


def test_get_devolutions_rejects_invalid_status(
    client: TestClient, repository: FakeDevolutionsRepository
) -> None:
    app.dependency_overrides[get_current_user] = lambda: _user(
        "0002", "Staff"
    )

    response = client.get(
        "/api/v1/devolutions",
        params={"status": "invalid"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.get_calls == []
