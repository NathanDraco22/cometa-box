from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.v1.bank_accounts.bank_accounts_controller import (
    bank_accounts_controller,
)
from appointment_business.repos.v1.bank_accounts import (
    BankAccountInDb,
    CreateBankAccount,
    UpdateBankAccount,
)
from appointment_business.repos.v1.users import UserInDb
from main import app
from middleware.depends import get_current_user

TENANT_HEADERS = {"X-Servin": "tenant-test"}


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


def _bank_account(
    bank_account_id: str = "ba_01",
    *,
    bank_code: str = "HN_BAC",
    bank_name: str = "BAC Credomatic Honduras",
    account_name: str = "BAC Ventas POS",
    is_active: bool = True,
    is_deleted: bool = False,
) -> BankAccountInDb:
    return BankAccountInDb(
        id=bank_account_id,
        bankCode=bank_code,
        bankName=bank_name,
        countryCode="HN",
        accountName=account_name,
        holderName="Inversiones Neptuno S.A.",
        accountNumber="741234567",
        isActive=is_active,
        searchPrefixes=["bac"],
        createdAt=1_700_000_000_000,
        updatedAt=None,
        isDeleted=is_deleted,
        deletedAt=None,
    )


class FakeBankAccountsRepository:
    def __init__(self, bank_accounts: list[BankAccountInDb]) -> None:
        self.bank_accounts = bank_accounts
        self.get_calls: list[dict[str, Any]] = []
        self.get_by_id_calls: list[str] = []
        self.create_calls: list[CreateBankAccount] = []
        self.update_calls: list[dict[str, Any]] = []
        self.delete_calls: list[str] = []

    async def create_bank_account(
        self, body: CreateBankAccount
    ) -> BankAccountInDb:
        self.create_calls.append(body)
        return _bank_account(
            "ba_new",
            bank_code=body.bankCode,
            bank_name=body.bankName,
            account_name=body.accountName,
            is_active=body.isActive,
        )

    async def get_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[BankAccountInDb]:
        self.get_calls.append(
            {
                "only_active": only_active,
                "limit": limit,
                "offset": offset,
            }
        )
        if only_active:
            return [item for item in self.bank_accounts if item.isActive]
        return self.bank_accounts

    async def get_bank_account_by_id(
        self, bank_account_id: str
    ) -> BankAccountInDb | None:
        self.get_by_id_calls.append(bank_account_id)
        for item in self.bank_accounts:
            if item.id == bank_account_id:
                return item
        return None

    async def update_bank_account_by_id(
        self, bank_account_id: str, body: UpdateBankAccount
    ) -> BankAccountInDb | None:
        self.update_calls.append(
            {"bank_account_id": bank_account_id, "body": body}
        )
        for item in self.bank_accounts:
            if item.id == bank_account_id:
                data = item.model_dump()
                data.update(body.model_dump(exclude_unset=True))
                data["updatedAt"] = 1_700_000_500_000
                return BankAccountInDb.model_validate(data)
        return None

    async def delete_bank_account_by_id(
        self, bank_account_id: str
    ) -> BankAccountInDb | None:
        self.delete_calls.append(bank_account_id)
        for item in self.bank_accounts:
            if item.id == bank_account_id:
                data = item.model_dump()
                data.update(
                    {
                        "isDeleted": True,
                        "isActive": False,
                        "deletedAt": 1_700_000_500_000,
                    }
                )
                return BankAccountInDb.model_validate(data)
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
) -> FakeBankAccountsRepository:
    fake = FakeBankAccountsRepository(
        [
            _bank_account("ba_01", account_name="BAC Ventas POS"),
            _bank_account(
                "ba_02",
                bank_code="HN_FICOHSA",
                bank_name="Banco Ficohsa",
                account_name="Ficohsa Matriz",
                is_active=False,
            ),
        ]
    )
    monkeypatch.setattr(
        bank_accounts_controller, "bank_accounts_repo", fake
    )
    return fake


@pytest.fixture
def admin_user() -> UserInDb:
    user = _user("0001", "Admin", role="admin")
    app.dependency_overrides[get_current_user] = lambda: user
    return user


@pytest.fixture
def staff_user() -> UserInDb:
    user = _user("0002", "Staff", role="staff", access_level=10)
    app.dependency_overrides[get_current_user] = lambda: user
    return user


def test_get_bank_accounts_passes_filters_and_returns_list_response(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts",
        params={"onlyActive": "true", "limit": 5, "offset": 2},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["data"][0]["id"] == "ba_01"
    assert repository.get_calls == [
        {"only_active": True, "limit": 5, "offset": 2}
    ]


def test_get_bank_accounts_defaults_pagination(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert repository.get_calls == [
        {"only_active": False, "limit": 50, "offset": 0}
    ]


def test_get_bank_accounts_requires_authentication(
    client: TestClient, repository: FakeBankAccountsRepository
) -> None:
    response = client.get(
        "/api/v1/bank-accounts", headers=TENANT_HEADERS
    )

    assert response.status_code == 401
    assert repository.get_calls == []


def test_get_bank_accounts_works_without_branch_header(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts", headers={"X-Servin": "tenant-test"}
    )

    assert response.status_code == 200
    assert len(repository.get_calls) == 1


def test_get_bank_accounts_requires_tenant(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get("/api/v1/bank-accounts")

    assert response.status_code == 400
    assert response.json()["code"] == "TENANT_REQUIRED"
    assert repository.get_calls == []


def test_get_bank_accounts_rejects_invalid_tenant(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts", headers={"X-Servin": "Invalid Tenant!"}
    )

    assert response.status_code == 400
    assert response.json()["code"] == "TENANT_INVALID"
    assert repository.get_calls == []


def test_get_bank_account_by_id(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts/ba_01", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    assert response.json()["id"] == "ba_01"
    assert repository.get_by_id_calls == ["ba_01"]


def test_get_bank_account_by_id_missing_returns_404(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.get(
        "/api/v1/bank-accounts/missing", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "BANK_ACCOUNT_NOT_FOUND"


def test_create_bank_account_as_admin(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/bank-accounts",
        json={
            "bankCode": "HN_BAC",
            "bankName": "  BAC Credomatic Honduras  ",
            "countryCode": "HN",
            "accountName": "  BAC Ventas POS  ",
            "holderName": "  Inversiones Neptuno S.A.  ",
            "accountNumber": "741234567",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == "ba_new"
    assert body["bankName"] == "BAC Credomatic Honduras"
    assert body["accountName"] == "BAC Ventas POS"
    assert len(repository.create_calls) == 1
    assert repository.create_calls[0].bankName == "BAC Credomatic Honduras"


def test_create_bank_account_forbidden_for_staff(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/bank-accounts",
        json={
            "bankCode": "HN_BAC",
            "bankName": "BAC",
            "accountName": "Ventas",
            "holderName": "Titular",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.create_calls == []


def test_create_bank_account_rejects_blank_required_fields(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.post(
        "/api/v1/bank-accounts",
        json={
            "bankCode": "HN_BAC",
            "bankName": "   ",
            "accountName": "Ventas",
            "holderName": "Titular",
        },
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 422
    assert repository.create_calls == []


def test_update_bank_account_as_admin(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.patch(
        "/api/v1/bank-accounts/ba_01",
        json={"accountName": "BAC Caja 2", "isActive": False},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["accountName"] == "BAC Caja 2"
    assert body["isActive"] is False
    assert len(repository.update_calls) == 1
    assert repository.update_calls[0]["bank_account_id"] == "ba_01"


def test_update_bank_account_missing_returns_404(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.patch(
        "/api/v1/bank-accounts/missing",
        json={"accountName": "Nueva"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 404
    assert response.json()["code"] == "BANK_ACCOUNT_NOT_FOUND"


def test_update_bank_account_forbidden_for_staff(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.patch(
        "/api/v1/bank-accounts/ba_01",
        json={"accountName": "Nueva"},
        headers=TENANT_HEADERS,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.update_calls == []


def test_delete_bank_account_as_admin_soft_deletes(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.delete(
        "/api/v1/bank-accounts/ba_01", headers=TENANT_HEADERS
    )

    assert response.status_code == 200
    body = response.json()
    assert body["isDeleted"] is True
    assert body["isActive"] is False
    assert repository.delete_calls == ["ba_01"]


def test_delete_bank_account_missing_returns_404(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    admin_user: UserInDb,
) -> None:
    response = client.delete(
        "/api/v1/bank-accounts/missing", headers=TENANT_HEADERS
    )

    assert response.status_code == 404
    assert response.json()["code"] == "BANK_ACCOUNT_NOT_FOUND"


def test_delete_bank_account_forbidden_for_staff(
    client: TestClient,
    repository: FakeBankAccountsRepository,
    staff_user: UserInDb,
) -> None:
    response = client.delete(
        "/api/v1/bank-accounts/ba_01", headers=TENANT_HEADERS
    )

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"
    assert repository.delete_calls == []
