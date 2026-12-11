from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.default_values import (
    ORIGIN_BRANCH_ID,
    ORIGIN_BRANCH_NAME,
    create_default_branch,
)
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.repos.v1.branches import (
    BranchesRepository,
    BranchInDb,
    CreateBranch,
    UpdateBranch,
)
from appointment_business.services.mongo_collections.v1 import BranchesCollection


def _branch_doc(
    branch_id: str,
    *,
    name: str = "Sucursal Norte",
    is_active: bool = True,
    is_deleted: bool = False,
) -> dict[str, Any]:
    return {
        "id": branch_id,
        "name": name,
        "idCard": "",
        "address": "",
        "email": "",
        "phone": "",
        "description": "",
        "imageUrl": None,
        "isActive": is_active,
        "searchPrefixes": [branch_id.lower(), name.lower()],
        "createdAt": 1,
        "updatedAt": None,
        "isDeleted": is_deleted,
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


class FakeProductsRepository:
    def __init__(self) -> None:
        self.backfilled_branches: list[str] = []

    async def backfill_branch_accounts(
        self, branch_id: str, batch_size: int = 500
    ) -> int:
        self.backfilled_branches.append(branch_id)
        return 0


class FakeBranchesDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            doc["id"]: deepcopy(doc) for doc in documents or []
        }

    async def create_branch(
        self, branch: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.documents[branch["id"]] = deepcopy(branch)
        return deepcopy(branch)

    async def get_all_branches(
        self, is_active: bool | None = None
    ) -> list[dict[str, Any]]:
        items = [
            deepcopy(doc)
            for doc in self.documents.values()
            if not doc.get("isDeleted", False)
        ]
        if is_active is not None:
            items = [doc for doc in items if doc.get("isActive") is is_active]
        return sorted(items, key=lambda doc: doc["createdAt"])

    async def get_branch_by_id(
        self, branch_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        doc = self.documents.get(branch_id)
        if doc is None or doc.get("isDeleted", False):
            return None
        return deepcopy(doc)

    async def update_branch_by_id(
        self,
        branch_id: str,
        branch: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        doc = self.documents.get(branch_id)
        if doc is None or doc.get("isDeleted", False):
            return None
        doc.update(deepcopy(branch))
        return deepcopy(doc)

    async def delete_branch_by_id(
        self,
        branch_id: str,
        deleted_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any] | None:
        doc = self.documents.get(branch_id)
        if doc is None or doc.get("isDeleted", False):
            return None
        doc["isDeleted"] = True
        doc["updatedAt"] = deleted_at or 100
        return deepcopy(doc)


class FakeBranchesCollection:
    def __init__(self) -> None:
        self.documents: dict[str, dict[str, Any]] = {}
        self.calls: int = 0

    async def create_branch_if_absent(
        self,
        branch_id: str,
        branch: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any]:
        self.calls += 1
        if branch_id not in self.documents:
            self.documents[branch_id] = deepcopy(branch)
        return deepcopy(self.documents[branch_id])


def test_branch_models_validation() -> None:
    created = CreateBranch(name="Sucursal Centro", phone="555-0100")
    assert created.isActive is True
    assert created.idCard == ""

    with pytest.raises(ValidationError):
        CreateBranch(name="")

    with pytest.raises(ValidationError):
        UpdateBranch(name="")

    in_db = BranchInDb(id="BR-0001", name="Sucursal Centro", createdAt=10)
    assert in_db.isDeleted is False
    assert in_db.updatedAt is None


def test_branch_policy_rules() -> None:
    assert BranchPolicy.is_origin_branch(ORIGIN_BRANCH_ID) is True
    assert BranchPolicy.is_origin_branch("BR-0001") is False

    delete_origin = BranchPolicy.can_delete(ORIGIN_BRANCH_ID)
    assert delete_origin.allowed is False
    assert delete_origin.code == "ORIGIN_BRANCH_CANNOT_DELETE"
    assert BranchPolicy.can_delete("BR-0001").allowed is True

    deactivate_origin = BranchPolicy.can_deactivate(ORIGIN_BRANCH_ID)
    assert deactivate_origin.allowed is False
    assert deactivate_origin.code == "ORIGIN_BRANCH_CANNOT_DEACTIVATE"
    assert BranchPolicy.can_deactivate("BR-0001").allowed is True

    assert (
        BranchPolicy.validate_branch_match(
            document_branch_id="BR-0001",
            related_branch_id="BR-0001",
        ).allowed
        is True
    )
    mismatch = BranchPolicy.validate_branch_match(
        document_branch_id="BR-0001",
        related_branch_id="ORIGIN_BRANCH",
    )
    assert mismatch.allowed is False
    assert mismatch.code == "BRANCH_MISMATCH"


@pytest.mark.asyncio
async def test_branches_repository_counter_and_crud() -> None:
    ds = FakeBranchesDataSource([_branch_doc(ORIGIN_BRANCH_ID, name="Origen")])
    counters = FakeCountersRepository()
    products_repo = FakeProductsRepository()
    repo = BranchesRepository(  # type: ignore[arg-type]
        branches_ds=ds,
        counters_repo=counters,
        products_repo=products_repo,
    )

    b1 = await repo.create_branch(CreateBranch(name="Sucursal Norte"))
    b2 = await repo.create_branch(CreateBranch(name="Sucursal Sur"))

    assert products_repo.backfilled_branches == ["BR-0001", "BR-0002"]

    assert b1.id == "BR-0001"
    assert b2.id == "BR-0002"
    assert counters.keys == ["branches", "branches"]
    assert "norte" in b1.searchPrefixes

    all_branches = await repo.get_all_branches()
    assert [b.id for b in all_branches] == [ORIGIN_BRANCH_ID, "BR-0001", "BR-0002"]

    updated = await repo.update_branch_by_id(
        "BR-0001", UpdateBranch(name="Norte Renovada", isActive=False)
    )
    assert updated.name == "Norte Renovada"
    assert updated.isActive is False
    assert updated.updatedAt is not None

    active_only = await repo.get_all_branches(is_active=True)
    assert [b.id for b in active_only] == [ORIGIN_BRANCH_ID, "BR-0002"]

    deleted = await repo.delete_branch_by_id("BR-0002")
    assert deleted.isDeleted is True
    assert await repo.get_branch_by_id("BR-0002") is None


@pytest.mark.asyncio
async def test_branches_repository_protects_origin_and_missing() -> None:
    ds = FakeBranchesDataSource([_branch_doc(ORIGIN_BRANCH_ID, name="Origen")])
    counters = FakeCountersRepository()
    repo = BranchesRepository(  # type: ignore[arg-type]
        branches_ds=ds,
        counters_repo=counters,
        products_repo=FakeProductsRepository(),
    )

    with pytest.raises(BusinessRuleException) as exc_deactivate:
        await repo.update_branch_by_id(
            ORIGIN_BRANCH_ID, UpdateBranch(isActive=False)
        )
    assert exc_deactivate.value.code == "ORIGIN_BRANCH_CANNOT_DEACTIVATE"

    with pytest.raises(BusinessRuleException) as exc_delete:
        await repo.delete_branch_by_id(ORIGIN_BRANCH_ID)
    assert exc_delete.value.code == "ORIGIN_BRANCH_CANNOT_DELETE"

    with pytest.raises(NotFoundException) as exc_update_missing:
        await repo.update_branch_by_id(
            "BR-9999", UpdateBranch(name="No existe")
        )
    assert exc_update_missing.value.code == "BRANCH_NOT_FOUND"

    with pytest.raises(NotFoundException) as exc_delete_missing:
        await repo.delete_branch_by_id("BR-9999")
    assert exc_delete_missing.value.code == "BRANCH_NOT_FOUND"


@pytest.mark.asyncio
async def test_create_default_branch_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_collection = FakeBranchesCollection()
    monkeypatch.setattr(
        BranchesCollection,
        "get_instance",
        classmethod(lambda cls, *args, **kwargs: fake_collection),
    )

    first = await create_default_branch()
    assert first.id == ORIGIN_BRANCH_ID
    assert first.name == ORIGIN_BRANCH_NAME
    assert first.isActive is True
    assert first.isDeleted is False

    # Simular personalización previa en BD
    fake_collection.documents[ORIGIN_BRANCH_ID]["name"] = "Casa Matriz"

    second = await create_default_branch("Otro Nombre")
    assert second.id == ORIGIN_BRANCH_ID
    assert second.name == "Casa Matriz"
    assert fake_collection.calls == 2
