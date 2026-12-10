from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    ProductAccountsCollection,
)


class ProductAccountsDataSource:
    async def create_many_product_accounts(
        self,
        product_accounts: list[dict[str, Any]],
        session: Any = None,
    ) -> None:
        collection = ProductAccountsCollection.get_instance()
        await collection.create_many_product_accounts(
            product_accounts, session=session
        )

    async def bulk_upsert_product_accounts(
        self,
        product_accounts: list[dict[str, Any]],
        session: Any = None,
    ) -> int:
        collection = ProductAccountsCollection.get_instance()
        return await collection.bulk_upsert_product_accounts(
            product_accounts, session=session
        )

    async def get_product_account(
        self,
        product_id: str,
        branch_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = ProductAccountsCollection.get_instance()
        return await collection.fetch_product_account(
            product_id, branch_id, session=session
        )

    async def get_product_accounts_by_product_ids(
        self,
        product_ids: list[str],
        branch_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = ProductAccountsCollection.get_instance()
        return await collection.fetch_product_accounts_by_product_ids(
            product_ids, branch_id, session=session
        )

    async def get_product_accounts_by_product(
        self,
        product_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = ProductAccountsCollection.get_instance()
        return await collection.fetch_product_accounts_by_product(
            product_id, session=session
        )

    async def upsert_product_account(
        self,
        product_id: str,
        branch_id: str,
        values: dict[str, Any],
        updated_at: int,
        created_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any]:
        collection = ProductAccountsCollection.get_instance()
        return await collection.upsert_product_account(
            product_id,
            branch_id,
            values,
            updated_at,
            created_at=created_at,
            session=session,
        )

    async def apply_quantity_attempts(
        self,
        attempts: list[dict[str, Any]],
        branch_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        collection = ProductAccountsCollection.get_instance()
        await collection.apply_quantity_attempts(
            attempts, branch_id, updated_at, session=session
        )

    async def increment_quantity(
        self,
        product_id: str,
        branch_id: str,
        delta: int,
        updated_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = ProductAccountsCollection.get_instance()
        return await collection.increment_quantity(
            product_id, branch_id, delta, updated_at, session=session
        )

    async def reset_quantity_for_product(
        self,
        product_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        collection = ProductAccountsCollection.get_instance()
        await collection.reset_quantity_for_product(
            product_id, updated_at, session=session
        )
