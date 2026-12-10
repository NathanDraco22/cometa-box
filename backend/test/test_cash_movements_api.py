from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.cash_movements.cash_movements_controller import (
    cash_movements_controller,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementTotals,
    CreateCashMovement,
    UpdateCashMovement,
)
from appointment_business.repos.v1.common import UserInfo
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


def _movement(
    movement_id: str = "m1",
    doc_number: str = "MOV-000001",
    movement_type: str = "in",
    amount: int = 1_500,
    reason: str = "Venta del día",
    created_by: UserInfo | None = None,
    is_deleted: bool = False,
) -> CashMovementInDb:
    return CashMovementInDb(
        id=movement_id,
        docNumber=doc_number,
        type=movement_type,  # type: ignore[arg-type]
        amount=amount,
        reason=reason,
        createdBy=created_by
        or UserInfo(id="0002", username="user-0002", fullName="Staff"),
        searchPrefixes=[],
        createdAt=1_700_000_000_000,
        updatedAt=None,
        isDeleted=is_deleted,
        deletedAt=None,
    )


class FakeCashMovementsRepository:
    def __init__(self, movements: list[CashMovementInDb]) -> None:
        self.movements = movements
        self.create_calls: list[tuple[CreateCashMovement, UserInDb]] = []
        self.get_calls: list[dict[str, Any]] = []
        self.totals_calls: list[dict[str, Any]] = []
        self.get_by_doc_calls: list[str] = []
        self.get_by_id_calls: list[str] = []
        self.update_calls: list[dict[str, Any]] = []
        self.delete_calls: list[dict[str, Any]] = []
        self.totals = CashMovementTotals(
            totalIn=1_500,
            totalOut=500,
            netBalance=1_000,
            countIn=1,
            countOut=1,
            count=2,
        )
        self.create_error: Exception | None = None
        self.update_error: Exception | None = None
        self.delete_error: Exception | None = None

    async def create_cash_movement(
        self, create: CreateCashMovement, created_by: UserInDb
    ) -> CashMovementInDb:
        self.create_calls.append((create, created_by))
        if self.create_error is not None:
            raise self.create_error
        return _movement(
            "m-new",
            "MOV-999999",
            create.type,
            create.amount,
            create.reason,
            created_by=UserInfo(
                id=created_by.id,
                username=created_by.username,
                fullName=created_by.fullName,
            ),
        )

    async def get_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[CashMovementInDb]:
        self.get_calls.append(
            {
                "movement_type": movement_type,
                "created_by": created_by,
                "start_date": start_date,
                "end_date": end_date,
                "limit": limit,
                "offset": offset,
            }
        )
        return self.movements

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> CashMovementTotals:
        self.totals_calls.append(
            {
                "movement_type": movement_type,
                "created_by": created_by,
                "start_date": start_date,
                "end_date": end_date,
            }
        )
        return self.totals

    async def get_cash_movement_by_id(
        self, movement_id: str, session: Any = None
    ) -> CashMovementInDb | None:
        self.get_by_id_calls.append(movement_id)
        for movement in self.movements:
            if movement.id == movement_id:
                return movement
        return None

    async def get_cash_movement_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> CashMovementInDb | None:
        self.get_by_doc_calls.append(doc_number)
        for movement in self.movements:
            if movement.docNumber == doc_number:
                return movement
        return None

    async def update_cash_movement(
        self,
        movement_id: str,
        update: UpdateCashMovement,
        auth_user: UserInDb,
    ) -> CashMovementInDb | None:
        self.update_calls.append(
            {
                "movement_id": movement_id,
                "update": update,
                "auth_user": auth_user,
            }
        )
        if self.update_error is not None:
            raise self.update_error
        for movement in self.movements:
            if movement.id == movement_id:
                data = movement.model_dump()
                if update.reason is not None:
                    data["reason"] = update.reason
                data["updatedAt"] = 1_700_000_500_000
                return CashMovementInDb.model_validate(data)
        return None

    async def delete_cash_movement(
        self, movement_id: str, auth_user: UserInDb
    ) -> CashMovementInDb | None:
        self.delete_calls.append(
            {"movement_id": movement_id, "auth_user": auth_user}
        )
        if self.delete_error is not None:
            raise self.delete_error
        for movement in self.movements:
            if movement.id == movement_id:
                data = movement.model_dump()
                data["isDeleted"] = True
                data["deletedAt"] = 1_700_000_500_000
                return CashMovementInDb.model_validate(data)
        return None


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
) -> FakeCashMovementsRepository:
    fake = FakeCashMovementsRepository(
        [
            _movement("m1", "MOV-000001", "in", 1_500, "Venta del día"),
            _movement("m2", "MOV-000002", "out", 500, "Compra de insumos"),
        ]
    )
    monkeypatch.setattr(
        cash_movements_controller, "cash_movements_repo", fake
    )
    return fake


@pytest.fixture
def auth_user() -> UserInDb:
    user = _user("0002", "Staff")
    app.dependency_overrides[get_current_user] = lambda: user
    return user


def test_create_cash_movement_in_uses_current_user(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "in", "amount": 1_500, "reason": "Venta del día"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "in"
    assert body["amount"] == 1_500
    assert body["createdBy"]["id"] == "0002"
    assert body["docNumber"] == "MOV-999999"
    assert len(repository.create_calls) == 1
    create, created_by = repository.create_calls[0]
    assert create.type == "in"
    assert created_by.id == auth_user.id


def test_create_cash_movement_out(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "out", "amount": 500, "reason": "Compra de insumos"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["type"] == "out"
    assert repository.create_calls[0][0].type == "out"


def test_get_cash_movements_passes_filters(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements",
        params={
            "type": "in",
            "createdBy": "0002",
            "startDate": 1_700_000_000_000,
            "endDate": 1_700_000_100_000,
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
            "movement_type": "in",
            "created_by": "0002",
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
            "limit": 5,
            "offset": 2,
        }
    ]


def test_get_cash_movements_defaults_pagination(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert repository.get_calls == [
        {
            "movement_type": None,
            "created_by": None,
            "start_date": None,
            "end_date": None,
            "limit": 50,
            "offset": 0,
        }
    ]


def test_get_cash_movement_totals(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements/totals",
        params={
            "type": "out",
            "createdBy": "0002",
            "startDate": 1_700_000_000_000,
            "endDate": 1_700_000_100_000,
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "totalIn": 1_500,
        "totalOut": 500,
        "netBalance": 1_000,
        "countIn": 1,
        "countOut": 1,
        "count": 2,
    }
    assert repository.totals_calls == [
        {
            "movement_type": "out",
            "created_by": "0002",
            "start_date": 1_700_000_000_000,
            "end_date": 1_700_000_100_000,
        }
    ]


def test_get_cash_movement_by_doc_number(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements/doc/MOV-000002", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "m2"
    assert repository.get_by_doc_calls == ["MOV-000002"]


def test_get_cash_movement_by_doc_number_missing_returns_404(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements/doc/MOV-404", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CASH_MOVEMENT_NOT_FOUND"


def test_get_cash_movement_by_id(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements/m1", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "m1"
    assert repository.get_by_id_calls == ["m1"]


def test_get_cash_movement_by_id_missing_returns_404(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CASH_MOVEMENT_NOT_FOUND"


def test_update_cash_movement_updates_reason(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.patch(
        "/api/v1/cash-movements/m1",
        json={"reason": "Venta corregida"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["reason"] == "Venta corregida"
    assert response.json()["amount"] == 1_500
    assert len(repository.update_calls) == 1
    recorded = repository.update_calls[0]
    assert recorded["movement_id"] == "m1"
    assert recorded["update"] == UpdateCashMovement(reason="Venta corregida")
    assert recorded["auth_user"].id == auth_user.id


def test_update_cash_movement_missing_returns_404(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.patch(
        "/api/v1/cash-movements/unknown",
        json={"reason": "Nada"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CASH_MOVEMENT_NOT_FOUND"


def test_update_cash_movement_forbidden_returns_400(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    repository.update_error = BusinessRuleException(
        "CASH_MOVEMENT_FORBIDDEN",
        "Solo el creador o un administrador puede modificarlo.",
    )

    response = client.patch(
        "/api/v1/cash-movements/m1",
        json={"reason": "Intento"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "CASH_MOVEMENT_FORBIDDEN"


def test_delete_cash_movement_soft_deletes(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.delete(
        "/api/v1/cash-movements/m1", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["isDeleted"] is True
    assert len(repository.delete_calls) == 1
    recorded = repository.delete_calls[0]
    assert recorded["movement_id"] == "m1"
    assert recorded["auth_user"].id == auth_user.id


def test_delete_cash_movement_missing_returns_404(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.delete(
        "/api/v1/cash-movements/unknown", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "CASH_MOVEMENT_NOT_FOUND"


def test_delete_cash_movement_forbidden_returns_400(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    repository.delete_error = BusinessRuleException(
        "CASH_MOVEMENT_FORBIDDEN",
        "Solo el creador o un administrador puede eliminarlo.",
    )

    response = client.delete(
        "/api/v1/cash-movements/m1", headers=TENANT_HEADERS
    )

    assert response.status_code == 400
    assert response.json()["code"] == "CASH_MOVEMENT_FORBIDDEN"


def test_create_cash_movement_billing_disabled_returns_400(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    repository.create_error = BusinessRuleException(
        "PRODUCTS_MODULE_DISABLED",
        "El módulo de facturación está deshabilitado.",
    )

    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "in", "amount": 100, "reason": "Prueba"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "PRODUCTS_MODULE_DISABLED"


def test_get_cash_movements_requires_authentication(
    client: TestClient, repository: FakeCashMovementsRepository
) -> None:
    response = client.get(
        "/api/v1/cash-movements", headers=TENANT_HEADERS
    )

    assert response.status_code == 401
    assert repository.get_calls == []


def test_get_cash_movements_rejects_invalid_type_query(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/cash-movements",
        params={"type": "sideways"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.get_calls == []


def test_create_cash_movement_rejects_invalid_type(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "sideways", "amount": 100, "reason": "Prueba"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.create_calls == []


def test_create_cash_movement_rejects_non_positive_amount(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "in", "amount": 0, "reason": "Prueba"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.create_calls == []


def test_create_cash_movement_rejects_empty_reason(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements",
        json={"type": "in", "amount": 100, "reason": "   "},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.create_calls == []


def test_create_cash_movement_rejects_empty_body(
    client: TestClient,
    repository: FakeCashMovementsRepository,
    auth_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/cash-movements", json={}, headers=TENANT_HEADERS
    )

    assert response.status_code == 422
    assert repository.create_calls == []
