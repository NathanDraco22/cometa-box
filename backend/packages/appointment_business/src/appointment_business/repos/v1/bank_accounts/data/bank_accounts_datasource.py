from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    BankAccountsCollection,
)


class BankAccountsDataSource:
    async def create_bank_account(
        self, bank_account: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = BankAccountsCollection.get_instance()
        await collection.create_bank_account(bank_account, session=session)
        return bank_account

    async def get_bank_accounts(
        self,
        only_active: bool = False,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = BankAccountsCollection.get_instance()
        return await collection.fetch_bank_accounts(
            only_active=only_active,
            limit=limit,
            offset=offset,
        )

    async def get_bank_account_by_id(
        self, bank_account_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = BankAccountsCollection.get_instance()
        return await collection.fetch_bank_account_by_id(
            bank_account_id, session=session
        )

    async def update_bank_account_by_id(
        self,
        bank_account_id: str,
        bank_account: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = BankAccountsCollection.get_instance()
        return await collection.update_bank_account_by_id(
            bank_account_id, bank_account, session=session
        )

    async def soft_delete_bank_account_by_id(
        self,
        bank_account_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = BankAccountsCollection.get_instance()
        return await collection.soft_delete_bank_account_by_id(
            bank_account_id, deleted_at, session=session
        )
