from typing import Any

from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.bank_accounts import (
    BankAccountPolicy,
)
from appointment_business.repos.v1.common.models import BankAccountSnapshot
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.bank_accounts_datasource import BankAccountsDataSource
from .models.bank_account_model import (
    BankAccountInDb,
    CreateBankAccount,
    UpdateBankAccount,
)


class BankAccountsRepository:
    _instance: "BankAccountsRepository|None" = None

    def __init__(self, bank_accounts_ds: BankAccountsDataSource):
        self.bank_accounts_ds = bank_accounts_ds

    @classmethod
    def get_instance(cls) -> "BankAccountsRepository":
        if cls._instance is None:
            cls._instance = cls(BankAccountsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(
        bank_name: str,
        account_name: str,
        holder_name: str,
        account_number: str,
    ) -> list[str]:
        return SearchTools.generate_prefixes(
            bank_name,
            account_name,
            holder_name,
            account_number,
        )

    @staticmethod
    def _validate_fields(
        *,
        bank_code: str | None,
        bank_name: str | None,
        account_name: str | None,
        holder_name: str | None,
    ) -> None:
        decision = BankAccountPolicy.validate_bank_account_fields(
            bank_code=bank_code,
            bank_name=bank_name,
            account_name=account_name,
            holder_name=holder_name,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "BANK_ACCOUNT_INVALID",
                decision.reason,
            )

    async def create_bank_account(
        self, create: CreateBankAccount, session: Any = None
    ) -> BankAccountInDb:
        self._validate_fields(
            bank_code=create.bankCode,
            bank_name=create.bankName,
            account_name=create.accountName,
            holder_name=create.holderName,
        )

        new_bank_account = BankAccountInDb(
            id=UuidTool.generate_uuid(),
            searchPrefixes=self._build_search_prefixes(
                create.bankName,
                create.accountName,
                create.holderName,
                create.accountNumber,
            ),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            isDeleted=False,
            **create.model_dump(),
        )

        await self.bank_accounts_ds.create_bank_account(
            new_bank_account.model_dump(), session=session
        )
        return new_bank_account

    async def get_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[BankAccountInDb]:
        results = await self.bank_accounts_ds.get_bank_accounts(
            only_active=only_active,
            limit=limit,
            offset=offset,
        )
        return [BankAccountInDb.model_validate(result) for result in results]

    async def get_bank_account_by_id(
        self, bank_account_id: str, session: Any = None
    ) -> BankAccountInDb | None:
        result = await self.bank_accounts_ds.get_bank_account_by_id(
            bank_account_id, session=session
        )
        if result is None:
            return None
        return BankAccountInDb.model_validate(result)

    async def update_bank_account_by_id(
        self,
        bank_account_id: str,
        update: UpdateBankAccount,
        session: Any = None,
    ) -> BankAccountInDb | None:
        existing = await self.get_bank_account_by_id(
            bank_account_id, session=session
        )
        if existing is None:
            return None

        data = {
            key: value
            for key, value in update.model_dump(exclude_unset=True).items()
            if value is not None
        }

        merged = {**existing.model_dump(), **data}
        self._validate_fields(
            bank_code=merged.get("bankCode"),
            bank_name=merged.get("bankName"),
            account_name=merged.get("accountName"),
            holder_name=merged.get("holderName"),
        )

        data["searchPrefixes"] = self._build_search_prefixes(
            str(merged.get("bankName", "")),
            str(merged.get("accountName", "")),
            str(merged.get("holderName", "")),
            str(merged.get("accountNumber", "")),
        )
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.bank_accounts_ds.update_bank_account_by_id(
            bank_account_id, data, session=session
        )
        if result is None:
            return None
        return BankAccountInDb.model_validate(result)

    async def delete_bank_account_by_id(
        self, bank_account_id: str, session: Any = None
    ) -> BankAccountInDb | None:
        result = await self.bank_accounts_ds.soft_delete_bank_account_by_id(
            bank_account_id,
            TimeTools.get_now_in_milliseconds(),
            session=session,
        )
        if result is None:
            return None
        return BankAccountInDb.model_validate(result)

    async def resolve_snapshot(
        self, bank_account_id: str, session: Any = None
    ) -> BankAccountSnapshot:
        bank_account = await self.get_bank_account_by_id(
            bank_account_id, session=session
        )
        if bank_account is None:
            raise BusinessRuleException("BANK_ACCOUNT_NOT_FOUND")

        if not bank_account.isActive:
            raise BusinessRuleException("BANK_ACCOUNT_INACTIVE")

        return BankAccountSnapshot(
            id=bank_account.id,
            bankCode=bank_account.bankCode,
            bankName=bank_account.bankName,
            accountName=bank_account.accountName,
            holderName=bank_account.holderName,
            accountNumber=bank_account.accountNumber,
        )
