from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.constants.central_america_banks import (
    CENTRAL_AMERICA_BANKS,
    get_bank_by_code,
    get_banks_by_country,
)
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.app_settings import AppSettingsPolicy
from appointment_business.core.policies.bank_accounts import BankAccountPolicy
from appointment_business.repos.v1.app_settings.models.app_setting_model import (
    AppSettingInDb,
)
from appointment_business.repos.v1.bank_accounts import (
    BankAccountInDb,
    BankAccountsRepository,
    CreateBankAccount,
    UpdateBankAccount,
)
from appointment_business.repos.v1.common.models import BankAccountSnapshot


def _bank_account_document(
    bank_account_id: str,
    *,
    bank_code: str = "HN_BAC",
    bank_name: str = "BAC Credomatic Honduras",
    country_code: str = "HN",
    account_name: str = "BAC Ventas POS",
    holder_name: str = "Inversiones Neptuno S.A.",
    account_number: str = "741234567",
    is_active: bool = True,
    is_deleted: bool = False,
    created_at: int = 1,
) -> dict[str, Any]:
    return {
        "id": bank_account_id,
        "bankCode": bank_code,
        "bankName": bank_name,
        "countryCode": country_code,
        "accountName": account_name,
        "holderName": holder_name,
        "accountNumber": account_number,
        "isActive": is_active,
        "searchPrefixes": ["bac", "ventas"],
        "createdAt": created_at,
        "updatedAt": None,
        "isDeleted": is_deleted,
        "deletedAt": None,
    }


class FakeBankAccountsDataSource:
    def __init__(self, documents: list[dict[str, Any]] | None = None) -> None:
        self.documents: dict[str, dict[str, Any]] = {
            document["id"]: deepcopy(document)
            for document in documents or []
        }
        self.created: list[dict[str, Any]] = []
        self.updated: list[dict[str, Any]] = []
        self.deleted: list[dict[str, Any]] = []
        self.last_session: Any = None

    async def create_bank_account(
        self, bank_account: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.last_session = session
        self.created.append(deepcopy(bank_account))
        self.documents[bank_account["id"]] = deepcopy(bank_account)
        return bank_account

    async def get_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        results = []
        for document in self.documents.values():
            if document.get("isDeleted"):
                continue
            if only_active and not document.get("isActive"):
                continue
            results.append(deepcopy(document))

        results.sort(key=lambda document: document.get("accountName", ""))
        end = offset + limit if limit is not None else None
        return results[offset:end]

    async def get_bank_account_by_id(
        self, bank_account_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        self.last_session = session
        document = self.documents.get(bank_account_id)
        if document is None or document.get("isDeleted"):
            return None
        return deepcopy(document)

    async def update_bank_account_by_id(
        self,
        bank_account_id: str,
        bank_account: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        self.last_session = session
        document = self.documents.get(bank_account_id)
        if document is None or document.get("isDeleted"):
            return None
        document.update(deepcopy(bank_account))
        self.updated.append(deepcopy(bank_account))
        return deepcopy(document)

    async def soft_delete_bank_account_by_id(
        self,
        bank_account_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        self.last_session = session
        document = self.documents.get(bank_account_id)
        if document is None or document.get("isDeleted"):
            return None
        document.update(
            {
                "isDeleted": True,
                "isActive": False,
                "deletedAt": deleted_at,
                "updatedAt": 999,
            }
        )
        self.deleted.append(deepcopy(document))
        return deepcopy(document)


def _repository(
    documents: list[dict[str, Any]] | None = None,
) -> tuple[BankAccountsRepository, FakeBankAccountsDataSource]:
    datasource = FakeBankAccountsDataSource(documents)
    repository = BankAccountsRepository(datasource)  # type: ignore[arg-type]
    return repository, datasource


def _create(**overrides: Any) -> CreateBankAccount:
    values: dict[str, Any] = {
        "bankCode": "HN_BAC",
        "bankName": "  BAC Credomatic Honduras  ",
        "countryCode": " HN ",
        "accountName": "  BAC Ventas POS  ",
        "holderName": "  Inversiones Neptuno S.A.  ",
        "accountNumber": "  741234567  ",
    }
    values.update(overrides)
    return CreateBankAccount(**values)


# --- Policy -----------------------------------------------------------------


def test_policy_requires_bank_account_only_for_card_and_transfer() -> None:
    assert BankAccountPolicy.requires_bank_account(True, "card") is True
    assert BankAccountPolicy.requires_bank_account(True, "transfer") is True
    assert BankAccountPolicy.requires_bank_account(True, " TRANSFER ") is True
    assert BankAccountPolicy.requires_bank_account(True, "cash") is False
    assert BankAccountPolicy.requires_bank_account(True, "credit") is False
    assert BankAccountPolicy.requires_bank_account(False, "card") is False


def test_policy_should_clear_bank_account() -> None:
    assert BankAccountPolicy.should_clear_bank_account("cash") is True
    assert BankAccountPolicy.should_clear_bank_account("credit") is True
    assert BankAccountPolicy.should_clear_bank_account("other") is True
    assert BankAccountPolicy.should_clear_bank_account("card") is False
    assert BankAccountPolicy.should_clear_bank_account("transfer") is False


def test_policy_validate_payment_bank_account() -> None:
    missing = BankAccountPolicy.validate_payment_bank_account(
        use_bank_accounts=True,
        payment_type="transfer",
        bank_account_id="   ",
    )
    assert missing.allowed is False
    assert missing.code == "BANK_ACCOUNT_REQUIRED"

    present = BankAccountPolicy.validate_payment_bank_account(
        use_bank_accounts=True,
        payment_type="card",
        bank_account_id="ba_01",
    )
    assert present.allowed is True
    assert present.code is None

    cash = BankAccountPolicy.validate_payment_bank_account(
        use_bank_accounts=True,
        payment_type="cash",
        bank_account_id=None,
    )
    assert cash.allowed is True

    disabled = BankAccountPolicy.validate_payment_bank_account(
        use_bank_accounts=False,
        payment_type="card",
        bank_account_id=None,
    )
    assert disabled.allowed is True


def test_policy_validate_mixed_payment_bank_accounts() -> None:
    allowed = BankAccountPolicy.validate_mixed_payment_bank_accounts(
        use_bank_accounts=True,
        parts=[
            {"method": "cash"},
            {"method": "card", "bankAccountId": "ba_01"},
            {"paymentType": "transfer", "bank_account_id": "ba_02"},
        ],
    )
    assert allowed.allowed is True

    denied = BankAccountPolicy.validate_mixed_payment_bank_accounts(
        use_bank_accounts=True,
        parts=[
            {"method": "cash"},
            {"method": "transfer", "bankAccountId": ""},
        ],
    )
    assert denied.allowed is False
    assert denied.code == "BANK_ACCOUNT_REQUIRED"

    disabled = BankAccountPolicy.validate_mixed_payment_bank_accounts(
        use_bank_accounts=False,
        parts=[{"method": "card"}],
    )
    assert disabled.allowed is True


def test_policy_validate_bank_account_fields() -> None:
    assert (
        BankAccountPolicy.validate_bank_account_fields(
            bank_code="HN_BAC",
            bank_name="BAC",
            account_name="Ventas",
            holder_name="Titular",
        ).allowed
        is True
    )

    invalid = BankAccountPolicy.validate_bank_account_fields(
        bank_code="HN_BAC",
        bank_name="   ",
        account_name="Ventas",
        holder_name="Titular",
    )
    assert invalid.allowed is False
    assert invalid.code == "BANK_ACCOUNT_INVALID"

    invalid_code = BankAccountPolicy.validate_bank_account_fields(
        bank_code=None,
        bank_name="BAC",
        account_name="Ventas",
        holder_name="Titular",
    )
    assert invalid_code.allowed is False
    assert invalid_code.code == "BANK_ACCOUNT_INVALID"


# --- Models -----------------------------------------------------------------


def test_models_normalize_strings_and_defaults() -> None:
    create = _create()

    assert create.bankCode == "HN_BAC"
    assert create.bankName == "BAC Credomatic Honduras"
    assert create.countryCode == "HN"
    assert create.accountName == "BAC Ventas POS"
    assert create.holderName == "Inversiones Neptuno S.A."
    assert create.accountNumber == "741234567"
    assert create.isActive is True

    minimal = CreateBankAccount(
        bankCode="OTHER",
        bankName="Cooperativa",
        accountName="Caja",
        holderName="Titular",
    )
    assert minimal.countryCode == ""
    assert minimal.accountNumber == ""


@pytest.mark.parametrize(
    "field_name",
    ["bankCode", "bankName", "accountName", "holderName"],
)
def test_models_reject_blank_required_fields(field_name: str) -> None:
    with pytest.raises(ValidationError):
        _create(**{field_name: "   "})


def test_update_model_normalizes_and_rejects_blank_required() -> None:
    update = UpdateBankAccount(
        bankName="  Banco Nuevo  ",
        accountNumber="  123  ",
        isActive=False,
    )
    assert update.bankName == "Banco Nuevo"
    assert update.accountNumber == "123"
    assert update.isActive is False
    assert update.bankCode is None

    with pytest.raises(ValidationError):
        UpdateBankAccount(accountName="   ")

    assert UpdateBankAccount().bankName is None


def test_bank_account_in_db_and_snapshot_models() -> None:
    model = BankAccountInDb.model_validate(
        _bank_account_document("ba_01")
    )
    assert model.bankCode == "HN_BAC"
    assert model.accountName == "BAC Ventas POS"
    assert model.isActive is True
    assert model.deletedAt is None

    snapshot = BankAccountSnapshot(
        id=model.id,
        bankCode=model.bankCode,
        bankName=model.bankName,
        accountName=model.accountName,
        holderName=model.holderName,
        accountNumber=model.accountNumber,
    )
    assert snapshot.model_dump() == {
        "id": "ba_01",
        "bankCode": "HN_BAC",
        "bankName": "BAC Credomatic Honduras",
        "accountName": "BAC Ventas POS",
        "holderName": "Inversiones Neptuno S.A.",
        "accountNumber": "741234567",
    }


# --- Catalog ----------------------------------------------------------------


def test_catalog_contains_central_america_countries_and_other() -> None:
    country_codes = {bank.countryCode for bank in CENTRAL_AMERICA_BANKS}
    assert {"GT", "SV", "HN", "NI", "CR", "PA", "OTHER"} <= country_codes

    honduras = get_banks_by_country("hn")
    assert honduras
    assert all(bank.countryCode == "HN" for bank in honduras)
    assert all(bank.countryName == "Honduras" for bank in honduras)

    bac = get_bank_by_code("hn_bac")
    assert bac is not None
    assert bac.name == "BAC Credomatic Honduras"
    assert bac.shortName == "BAC Credomatic"

    other = get_bank_by_code("OTHER")
    assert other is not None
    assert other.countryCode == "OTHER"


def test_catalog_unknown_bank_returns_none() -> None:
    assert get_bank_by_code("XX_UNKNOWN") is None
    assert get_banks_by_country("XX") == []


# --- Create -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_bank_account_generates_id_timestamps_and_prefixes() -> None:
    repository, datasource = _repository()

    created = await repository.create_bank_account(_create())

    assert created.id
    assert created.createdAt > 0
    assert created.updatedAt is None
    assert created.isDeleted is False
    assert "bac" in created.searchPrefixes
    assert "ventas" in created.searchPrefixes
    assert "neptuno" in created.searchPrefixes
    assert "inversiones" in created.searchPrefixes
    assert "741" in created.searchPrefixes
    assert datasource.created[0]["bankName"] == "BAC Credomatic Honduras"
    assert datasource.created[0]["searchPrefixes"] == created.searchPrefixes


@pytest.mark.asyncio
async def test_create_bank_account_rejects_invalid_fields() -> None:
    repository, datasource = _repository()
    invalid = CreateBankAccount.model_construct(
        bankCode="HN_BAC",
        bankName="   ",
        countryCode="",
        accountName="Ventas",
        holderName="Titular",
        accountNumber="",
        isActive=True,
    )

    with pytest.raises(BusinessRuleException) as error:
        await repository.create_bank_account(invalid)

    assert error.value.code == "BANK_ACCOUNT_INVALID"
    assert datasource.created == []


# --- Reads ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_bank_accounts_filters_only_active_and_paginates() -> None:
    repository, _ = _repository(
        documents=[
            _bank_account_document(
                "BA1",
                account_name="Cuenta A",
                is_active=True,
            ),
            _bank_account_document(
                "BA2",
                account_name="Cuenta B",
                is_active=False,
            ),
            _bank_account_document(
                "BA3",
                account_name="Cuenta C",
                is_active=True,
            ),
            _bank_account_document(
                "BA4",
                account_name="Cuenta D",
                is_deleted=True,
            ),
        ]
    )

    everything = await repository.get_bank_accounts()
    assert [item.id for item in everything] == ["BA1", "BA2", "BA3"]

    only_active = await repository.get_bank_accounts(only_active=True)
    assert [item.id for item in only_active] == ["BA1", "BA3"]

    page = await repository.get_bank_accounts(limit=1, offset=1)
    assert [item.id for item in page] == ["BA2"]

    all_items = await repository.get_bank_accounts(limit=None)
    assert [item.id for item in all_items] == ["BA1", "BA2", "BA3"]


@pytest.mark.asyncio
async def test_get_bank_account_by_id_excludes_missing_and_deleted() -> None:
    repository, _ = _repository(
        documents=[
            _bank_account_document("BA1"),
            _bank_account_document("BA2", is_deleted=True),
        ]
    )

    assert (await repository.get_bank_account_by_id("BA1")) is not None
    assert await repository.get_bank_account_by_id("BA2") is None
    assert await repository.get_bank_account_by_id("MISSING") is None


# --- Update -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_update_bank_account_rebuilds_search_prefixes() -> None:
    repository, datasource = _repository(
        documents=[_bank_account_document("BA1")]
    )

    updated = await repository.update_bank_account_by_id(
        "BA1",
        UpdateBankAccount(
            bankName="Banco Nuevo",
            accountName="Caja Matriz",
            holderName="Titular Nuevo",
            accountNumber="999",
        ),
    )

    assert updated is not None
    assert updated.bankName == "Banco Nuevo"
    assert updated.accountName == "Caja Matriz"
    assert updated.holderName == "Titular Nuevo"
    assert updated.accountNumber == "999"
    assert updated.updatedAt is not None
    assert "nuevo" in updated.searchPrefixes
    assert "matriz" in updated.searchPrefixes
    assert "999" in updated.searchPrefixes
    assert datasource.updated

    deactivated = await repository.update_bank_account_by_id(
        "BA1", UpdateBankAccount(isActive=False)
    )
    assert deactivated is not None
    assert deactivated.isActive is False


@pytest.mark.asyncio
async def test_update_missing_bank_account_returns_none() -> None:
    repository, _ = _repository()

    assert (
        await repository.update_bank_account_by_id(
            "MISSING", UpdateBankAccount(accountName="Nueva")
        )
        is None
    )


# --- Delete -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_bank_account_is_soft_and_deactivates() -> None:
    repository, datasource = _repository(
        documents=[_bank_account_document("BA1")]
    )

    deleted = await repository.delete_bank_account_by_id("BA1")

    assert deleted is not None
    assert deleted.isDeleted is True
    assert deleted.isActive is False
    assert deleted.deletedAt is not None
    assert deleted.updatedAt is not None
    assert datasource.documents["BA1"]["isDeleted"] is True
    assert datasource.documents["BA1"]["isActive"] is False

    assert await repository.get_bank_account_by_id("BA1") is None
    assert await repository.delete_bank_account_by_id("BA1") is None


# --- Snapshot ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_resolve_snapshot_returns_immutable_data() -> None:
    repository, datasource = _repository(
        documents=[_bank_account_document("BA1")]
    )

    snapshot = await repository.resolve_snapshot("BA1", session="session-1")

    assert snapshot.id == "BA1"
    assert snapshot.bankCode == "HN_BAC"
    assert snapshot.bankName == "BAC Credomatic Honduras"
    assert snapshot.accountName == "BAC Ventas POS"
    assert snapshot.holderName == "Inversiones Neptuno S.A."
    assert snapshot.accountNumber == "741234567"
    assert datasource.last_session == "session-1"


@pytest.mark.asyncio
async def test_resolve_snapshot_rejects_missing_and_inactive() -> None:
    repository, _ = _repository(
        documents=[
            _bank_account_document("BA_INACTIVE", is_active=False),
            _bank_account_document("BA_DELETED", is_deleted=True),
        ]
    )

    with pytest.raises(BusinessRuleException) as missing:
        await repository.resolve_snapshot("MISSING")
    assert missing.value.code == "BANK_ACCOUNT_NOT_FOUND"

    with pytest.raises(BusinessRuleException) as inactive:
        await repository.resolve_snapshot("BA_INACTIVE")
    assert inactive.value.code == "BANK_ACCOUNT_INACTIVE"

    with pytest.raises(BusinessRuleException) as deleted:
        await repository.resolve_snapshot("BA_DELETED")
    assert deleted.value.code == "BANK_ACCOUNT_NOT_FOUND"


# --- AppSettings ------------------------------------------------------------


def test_app_settings_policy_exposes_bank_accounts_flag() -> None:
    settings = AppSettingInDb(createdAt=1, useBankAccounts=True)
    policy = AppSettingsPolicy.from_settings(settings)

    assert policy.use_bank_accounts is True
    assert policy.bank_accounts_enabled is True

    disabled = AppSettingsPolicy.from_settings(AppSettingInDb(createdAt=1))
    assert disabled.bank_accounts_enabled is False
