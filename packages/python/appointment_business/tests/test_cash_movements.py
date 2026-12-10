from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.cash_movements import (
    CashMovementPolicy,
)
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.cash_movements import (
    CashMovementInDb,
    CashMovementsRepository,
    CashMovementTotals,
    CreateCashMovement,
    UpdateCashMovement,
)
from appointment_business.repos.v1.users import UserInDb


def _user(user_id: str = "U1", role: str = "staff") -> UserInDb:
    return UserInDb(
        id=user_id,
        username=f"user-{user_id}",
        fullName=f"User {user_id}",
        password="hashed",
        role=role,  # type: ignore[arg-type]
        createdAt=1,
    )


def _settings(**overrides: Any) -> AppSettingInDb:
    values: dict[str, Any] = {
        "createdAt": 1,
        "enableBillingModule": True,
    }
    values.update(overrides)
    return AppSettingInDb(**values)


def _movement_document(
    movement_id: str,
    *,
    doc_number: str,
    movement_type: str = "in",
    amount: int = 1000,
    reason: str = "Venta",
    created_by: str = "U1",
    created_at: int = 1,
    is_deleted: bool = False,
) -> dict[str, Any]:
    return {
        "id": movement_id,
        "docNumber": doc_number,
        "type": movement_type,
        "amount": amount,
        "reason": reason,
        "createdBy": {
            "id": created_by,
            "username": f"user-{created_by}",
            "fullName": f"User {created_by}",
        },
        "searchPrefixes": ["mov", reason.lower()],
        "createdAt": created_at,
        "updatedAt": None,
        "isDeleted": is_deleted,
        "deletedAt": None,
    }


class FakeCountersRepository:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.keys: list[str] = []

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> SimpleNamespace:
        self.keys.append(counter_name)
        self.values[counter_name] = self.values.get(counter_name, 0) + 1
        return SimpleNamespace(value=self.values[counter_name])


class FakeAppSettingsRepository:
    def __init__(self, settings: AppSettingInDb | None = None) -> None:
        self.settings = settings or _settings()

    async def get_or_create_settings(self) -> AppSettingInDb:
        return self.settings


class FakeCashMovementsDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []

    async def create_cash_movement(
        self, cash_movement: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.created.append(deepcopy(cash_movement))
        self.documents[cash_movement["id"]] = deepcopy(cash_movement)
        return cash_movement

    async def get_cash_movement_by_id(
        self, cash_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        document = self.documents.get(cash_movement_id)
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def get_cash_movement_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        for document in self.documents.values():
            if (
                document.get("docNumber") == doc_number
                and not document.get("isDeleted")
            ):
                return deepcopy(document)
        return None

    async def get_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        results = []
        for document in self.documents.values():
            if document.get("isDeleted"):
                continue
            if (
                movement_type is not None
                and document.get("type") != movement_type
            ):
                continue
            if (
                created_by is not None
                and document.get("createdBy", {}).get("id") != created_by
            ):
                continue
            if (
                start_date is not None
                and document.get("createdAt", 0) < start_date
            ):
                continue
            if (
                end_date is not None
                and document.get("createdAt", 0) > end_date
            ):
                continue
            results.append(deepcopy(document))

        results.sort(key=lambda document: document.get("createdAt", 0), reverse=True)
        return results[offset : offset + limit if limit is not None else None]

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> CashMovementTotals:
        documents = await self.get_cash_movements(
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
            limit=None,
            offset=0,
        )

        total_in = sum(
            document["amount"]
            for document in documents
            if document.get("type") == "in"
        )
        total_out = sum(
            document["amount"]
            for document in documents
            if document.get("type") == "out"
        )
        count_in = sum(
            1 for document in documents if document.get("type") == "in"
        )
        count_out = sum(
            1 for document in documents if document.get("type") == "out"
        )

        return CashMovementTotals(
            totalIn=total_in,
            totalOut=total_out,
            netBalance=total_in - total_out,
            countIn=count_in,
            countOut=count_out,
            count=len(documents),
        )

    async def update_cash_movement_by_id(
        self,
        cash_movement_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(cash_movement_id)
        if document is None or document.get("isDeleted"):
            return None
        document.update(deepcopy(data))
        return deepcopy(document)

    async def soft_delete_cash_movement_by_id(
        self,
        cash_movement_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        document = self.documents.get(cash_movement_id)
        if document is None or document.get("isDeleted"):
            return None
        document.update(
            {
                "isDeleted": True,
                "deletedAt": deleted_at,
                "updatedAt": 999,
            }
        )
        return deepcopy(document)


def _repository(
    *,
    documents: list[dict[str, Any]] | None = None,
    settings: AppSettingInDb | None = None,
) -> tuple[CashMovementsRepository, FakeCashMovementsDataSource]:
    datasource = FakeCashMovementsDataSource(documents)
    repository = CashMovementsRepository(
        datasource,  # type: ignore[arg-type]
        FakeCountersRepository(),  # type: ignore[arg-type]
        FakeAppSettingsRepository(settings),  # type: ignore[arg-type]
    )
    return repository, datasource


def _create(
    movement_type: str = "in",
    amount: int = 1000,
    reason: str = "Venta",
) -> CreateCashMovement:
    return CreateCashMovement(
        type=movement_type,  # type: ignore[arg-type]
        amount=amount,
        reason=reason,
    )


# --- Policy -----------------------------------------------------------------


def test_policy_validation_rules() -> None:
    disabled = CashMovementPolicy.validate_creation(
        billing_enabled=False,
        amount=1000,
        reason="Venta",
    )
    assert disabled.allowed is False
    assert disabled.code == "BILLING_MODULE_DISABLED"

    invalid_amount = CashMovementPolicy.validate_creation(
        billing_enabled=True,
        amount=0,
        reason="Venta",
    )
    assert invalid_amount.allowed is False
    assert invalid_amount.code == "CASH_MOVEMENT_INVALID_AMOUNT"

    empty_reason = CashMovementPolicy.validate_creation(
        billing_enabled=True,
        amount=1000,
        reason="   ",
    )
    assert empty_reason.allowed is False
    assert empty_reason.code == "CASH_MOVEMENT_EMPTY_REASON"

    allowed = CashMovementPolicy.validate_creation(
        billing_enabled=True,
        amount=1000,
        reason="Venta",
    )
    assert allowed.allowed is True
    assert allowed.code is None


def test_policy_permissions() -> None:
    creator = CashMovementPolicy.can_modify_or_delete(
        auth_user_id="U1",
        auth_user_role="staff",
        created_by_id="U1",
    )
    assert creator.allowed is True

    admin = CashMovementPolicy.can_modify_or_delete(
        auth_user_id="ADMIN",
        auth_user_role="admin",
        created_by_id="U1",
    )
    assert admin.allowed is True

    forbidden = CashMovementPolicy.can_modify_or_delete(
        auth_user_id="U2",
        auth_user_role="staff",
        created_by_id="U1",
    )
    assert forbidden.allowed is False
    assert forbidden.code == "CASH_MOVEMENT_FORBIDDEN"

    anonymous = CashMovementPolicy.can_modify_or_delete(
        auth_user_id=None,
        auth_user_role=None,
        created_by_id="U1",
    )
    assert anonymous.allowed is False
    assert anonymous.code == "CASH_MOVEMENT_AUTH_REQUIRED"


# --- Models -----------------------------------------------------------------


def test_models_strip_and_reject_blank_reason() -> None:
    assert _create(reason="  Venta  ").reason == "Venta"

    with pytest.raises(ValidationError):
        _create(reason="   ")

    with pytest.raises(ValidationError):
        UpdateCashMovement(reason="   ")

    assert UpdateCashMovement(reason="  Ajuste  ").reason == "Ajuste"
    assert UpdateCashMovement().reason is None


def test_create_ignores_spoofed_created_by() -> None:
    create = CreateCashMovement.model_validate(
        {
            "type": "in",
            "amount": 1000,
            "reason": "Venta",
            "createdBy": {
                "id": "EVIL",
                "username": "evil",
                "fullName": "Evil",
            },
            "docNumber": "HACK-1",
        }
    )
    assert not hasattr(create, "createdBy")
    assert not hasattr(create, "docNumber")


def test_cash_movement_totals_defaults() -> None:
    totals = CashMovementTotals()
    assert totals.totalIn == 0
    assert totals.totalOut == 0
    assert totals.netBalance == 0
    assert totals.countIn == 0
    assert totals.countOut == 0
    assert totals.count == 0


# --- Create -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_in_and_out_movements() -> None:
    repository, datasource = _repository()

    incoming = await repository.create_cash_movement(
        _create("in", 2500, "Venta de contado"), _user()
    )
    outgoing = await repository.create_cash_movement(
        _create("out", 800, "Compra de insumos"), _user()
    )

    assert incoming.docNumber == "MOV-000001"
    assert outgoing.docNumber == "MOV-000002"
    assert incoming.type == "in"
    assert incoming.amount == 2500
    assert incoming.createdBy.id == "U1"
    assert incoming.createdBy.fullName == "User U1"
    assert incoming.createdAt > 0
    assert incoming.updatedAt is None
    assert incoming.isDeleted is False
    assert "mov" in incoming.searchPrefixes
    assert "venta" in incoming.searchPrefixes
    assert len(datasource.created) == 2
    assert datasource.created[0]["docNumber"] == "MOV-000001"


@pytest.mark.asyncio
async def test_create_injects_authenticated_user_over_spoofed_input() -> None:
    repository, _ = _repository()
    spoofed = CreateCashMovement.model_validate(
        {
            "type": "out",
            "amount": 500,
            "reason": "Ajuste",
            "createdBy": {
                "id": "EVIL",
                "username": "evil",
                "fullName": "Evil",
            },
        }
    )

    movement = await repository.create_cash_movement(spoofed, _user("U9"))

    assert movement.createdBy.id == "U9"
    assert movement.createdBy.username == "user-U9"


@pytest.mark.asyncio
async def test_create_is_gated_by_billing_module() -> None:
    repository, datasource = _repository(
        settings=_settings(enableBillingModule=False)
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_cash_movement(_create(), _user())

    assert error.value.code == "BILLING_MODULE_DISABLED"
    assert datasource.created == []


@pytest.mark.asyncio
async def test_get_by_doc_number() -> None:
    repository, _ = _repository()
    created = await repository.create_cash_movement(_create(), _user())

    found = await repository.get_cash_movement_by_doc_number(created.docNumber)
    assert found is not None
    assert found.id == created.id

    assert await repository.get_cash_movement_by_doc_number("MOV-999999") is None


# --- Reads ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_filters_pagination_and_soft_delete_exclusion() -> None:
    documents = [
        _movement_document(
            "M1",
            doc_number="MOV-000001",
            movement_type="in",
            created_by="U1",
            created_at=10,
        ),
        _movement_document(
            "M2",
            doc_number="MOV-000002",
            movement_type="out",
            created_by="U1",
            created_at=20,
        ),
        _movement_document(
            "M3",
            doc_number="MOV-000003",
            movement_type="in",
            created_by="U2",
            created_at=30,
        ),
        _movement_document(
            "M4",
            doc_number="MOV-000004",
            movement_type="in",
            created_by="U2",
            created_at=40,
            is_deleted=True,
        ),
    ]
    repository, _ = _repository(documents=documents)

    everything = await repository.get_cash_movements()
    assert [movement.id for movement in everything] == ["M3", "M2", "M1"]

    incoming = await repository.get_cash_movements(movement_type="in")
    assert [movement.id for movement in incoming] == ["M3", "M1"]

    by_user = await repository.get_cash_movements(created_by="U2")
    assert [movement.id for movement in by_user] == ["M3"]

    by_range = await repository.get_cash_movements(
        start_date=15, end_date=35
    )
    assert [movement.id for movement in by_range] == ["M3", "M2"]

    page = await repository.get_cash_movements(limit=1, offset=1)
    assert [movement.id for movement in page] == ["M2"]

    all_pages = await repository.get_cash_movements(limit=None)
    assert [movement.id for movement in all_pages] == ["M3", "M2", "M1"]


@pytest.mark.asyncio
async def test_totals_sum_counts_and_negative_net_balance() -> None:
    documents = [
        _movement_document(
            "M1",
            doc_number="MOV-000001",
            movement_type="in",
            amount=1000,
            created_at=10,
        ),
        _movement_document(
            "M2",
            doc_number="MOV-000002",
            movement_type="in",
            amount=500,
            created_at=20,
        ),
        _movement_document(
            "M3",
            doc_number="MOV-000003",
            movement_type="out",
            amount=2000,
            created_at=30,
        ),
        _movement_document(
            "M4",
            doc_number="MOV-000004",
            movement_type="out",
            amount=100,
            created_at=40,
            is_deleted=True,
        ),
    ]
    repository, _ = _repository(documents=documents)

    totals = await repository.get_totals()
    assert isinstance(totals, CashMovementTotals)
    assert totals.totalIn == 1500
    assert totals.totalOut == 2000
    assert totals.netBalance == -500
    assert totals.countIn == 2
    assert totals.countOut == 1
    assert totals.count == 3

    only_out = await repository.get_totals(movement_type="out")
    assert only_out.totalIn == 0
    assert only_out.totalOut == 2000
    assert only_out.netBalance == -2000

    by_user = await repository.get_totals(created_by="U1")
    assert by_user.count == 3


# --- Update -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_creator_updates_reason_only() -> None:
    repository, _ = _repository()
    created = await repository.create_cash_movement(
        _create("in", 2500, "Venta original"), _user()
    )

    updated = await repository.update_cash_movement(
        created.id,
        UpdateCashMovement(reason="  Venta corregida  "),
        _user("U1"),
    )

    assert updated is not None
    assert updated.reason == "Venta corregida"
    assert updated.amount == 2500
    assert updated.type == "in"
    assert updated.updatedAt is not None
    assert "corregida" in updated.searchPrefixes


@pytest.mark.asyncio
async def test_admin_updates_other_users_movement() -> None:
    repository, _ = _repository()
    created = await repository.create_cash_movement(_create(), _user("U1"))

    updated = await repository.update_cash_movement(
        created.id,
        UpdateCashMovement(reason="Revisado"),
        _user("ADMIN", role="admin"),
    )

    assert updated is not None
    assert updated.reason == "Revisado"


@pytest.mark.asyncio
async def test_other_staff_cannot_update_movement() -> None:
    repository, _ = _repository()
    created = await repository.create_cash_movement(_create(), _user("U1"))

    with pytest.raises(BusinessRuleException) as error:
        await repository.update_cash_movement(
            created.id,
            UpdateCashMovement(reason="Intento"),
            _user("U2"),
        )

    assert error.value.code == "CASH_MOVEMENT_FORBIDDEN"


@pytest.mark.asyncio
async def test_update_missing_or_deleted_returns_none() -> None:
    repository, _ = _repository(
        documents=[
            _movement_document(
                "M1",
                doc_number="MOV-000001",
                is_deleted=True,
            )
        ]
    )

    assert (
        await repository.update_cash_movement(
            "MISSING",
            UpdateCashMovement(reason="Nada"),
            _user(),
        )
        is None
    )
    assert (
        await repository.update_cash_movement(
            "M1",
            UpdateCashMovement(reason="Nada"),
            _user(),
        )
        is None
    )


# --- Delete -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_creator_soft_deletes_movement() -> None:
    repository, datasource = _repository()
    created = await repository.create_cash_movement(_create(), _user("U1"))

    deleted = await repository.delete_cash_movement(created.id, _user("U1"))

    assert deleted is not None
    assert deleted.isDeleted is True
    assert deleted.deletedAt is not None
    assert deleted.updatedAt is not None
    assert datasource.documents[created.id]["isDeleted"] is True

    assert await repository.delete_cash_movement(created.id, _user("U1")) is None
    assert await repository.get_cash_movement_by_id(created.id) is None


@pytest.mark.asyncio
async def test_admin_soft_deletes_and_other_staff_is_forbidden() -> None:
    repository, _ = _repository()
    created = await repository.create_cash_movement(_create(), _user("U1"))

    with pytest.raises(BusinessRuleException) as error:
        await repository.delete_cash_movement(created.id, _user("U2"))
    assert error.value.code == "CASH_MOVEMENT_FORBIDDEN"

    deleted = await repository.delete_cash_movement(
        created.id, _user("ADMIN", role="admin")
    )
    assert deleted is not None
    assert deleted.isDeleted is True


def test_movement_in_db_model_accepts_document() -> None:
    model = CashMovementInDb.model_validate(
        _movement_document("M1", doc_number="MOV-000001")
    )
    assert model.type == "in"
    assert model.amount == 1000
    assert model.deletedAt is None
