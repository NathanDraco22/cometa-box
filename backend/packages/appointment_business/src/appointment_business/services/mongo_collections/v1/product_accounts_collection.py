from typing import Any

from pymongo import IndexModel, ReturnDocument, UpdateOne

from appointment_business.services import BaseMongoCollection


class ProductAccountsCollection(BaseMongoCollection):
    """Per-branch product accounts.

    The natural key is ``(productId, branchId)``; there is no ``id`` field.
    Every bulk operation keeps that key so retries are idempotent.
    """

    collection_name = "ProductAccounts"
    UNIQUE_INDEX_NAME = "ux_product_accounts_product_branch"

    async def create_indexes(self) -> None:
        collection = self._collection
        await collection.create_indexes(
            [
                IndexModel(
                    [("productId", 1), ("branchId", 1)],
                    unique=True,
                    name=self.UNIQUE_INDEX_NAME,
                ),
                IndexModel(
                    [("branchId", 1), ("productId", 1)],
                    name="ix_product_accounts_branch_product",
                ),
            ]
        )

    async def has_unique_product_branch_index(self) -> bool:
        indexes = await self._collection.index_information()
        index = indexes.get(self.UNIQUE_INDEX_NAME)
        return bool(index and index.get("unique"))

    async def create_many_product_accounts(
        self,
        product_accounts: list[dict[str, Any]],
        session: Any = None,
    ) -> None:
        if not product_accounts:
            return
        collection = self._collection
        await collection.insert_many(product_accounts, session=session)

    async def bulk_upsert_product_accounts(
        self,
        product_accounts: list[dict[str, Any]],
        session: Any = None,
    ) -> int:
        """Insert missing accounts without touching existing quantities.

        Returns the number of documents actually inserted (``upserted_count``).
        """

        if not product_accounts:
            return 0

        operations = [
            UpdateOne(
                {
                    "productId": account["productId"],
                    "branchId": account["branchId"],
                },
                {"$setOnInsert": account},
                upsert=True,
            )
            for account in product_accounts
        ]
        collection = self._collection
        result = await collection.bulk_write(operations, session=session)
        return result.upserted_count

    async def fetch_product_account(
        self,
        product_id: str,
        branch_id: str,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {
                "productId": product_id,
                "branchId": branch_id,
                "isDeleted": {"$ne": True},
            },
            session=session,
        )

    async def fetch_product_accounts_by_product_ids(
        self,
        product_ids: list[str],
        branch_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        if not product_ids:
            return []

        collection = self._collection
        cursor = collection.find(
            {
                "productId": {"$in": product_ids},
                "branchId": branch_id,
                "isDeleted": {"$ne": True},
            },
            session=session,
        )
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def fetch_product_accounts_by_product(
        self,
        product_id: str,
        session: Any = None,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find(
            {"productId": product_id, "isDeleted": {"$ne": True}},
            session=session,
        ).sort("branchId", 1)
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def upsert_product_account(
        self,
        product_id: str,
        branch_id: str,
        values: dict[str, Any],
        updated_at: int,
        created_at: int | None = None,
        session: Any = None,
    ) -> dict[str, Any]:
        collection = self._collection

        set_fields = dict(values)
        set_fields["updatedAt"] = updated_at
        set_fields["isDeleted"] = False

        update: dict[str, Any] = {"$set": set_fields}
        set_on_insert = {"createdAt": created_at or updated_at}
        update["$setOnInsert"] = set_on_insert

        result = await collection.find_one_and_update(
            {"productId": product_id, "branchId": branch_id},
            update,
            upsert=True,
            return_document=ReturnDocument.AFTER,
            session=session,
        )
        return result if result is not None else {}

    async def increment_quantity(
        self,
        product_id: str,
        branch_id: str,
        delta: int,
        updated_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        """Atomically increment stock, enforcing a zero floor for decreases.

        Billing uses ``apply_quantity_attempts`` instead: that path allows
        overselling and can persist a negative quantity. Manual adjustments use
        this method and never go below zero.
        """

        collection = self._collection
        filter_query: dict[str, Any] = {
            "productId": product_id,
            "branchId": branch_id,
        }
        if delta < 0:
            filter_query["quantity"] = {"$gte": -delta}

        update: dict[str, Any] = {
            "$inc": {"quantity": delta},
            "$set": {"updatedAt": updated_at, "isDeleted": False},
            "$setOnInsert": {
                "createdAt": updated_at,
                "cost": 0,
                "price1": 0,
                "price2": 0,
                "price3": 0,
            },
        }

        return await collection.find_one_and_update(
            filter_query,
            update,
            upsert=delta >= 0,
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def apply_quantity_attempts(
        self,
        attempts: list[dict[str, Any]],
        branch_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        grouped: dict[str, int] = {}
        for attempt in attempts:
            delta = attempt["delta"]
            if delta == 0:
                continue
            product_id = attempt["productId"]
            grouped[product_id] = grouped.get(product_id, 0) + delta

        if not grouped:
            return

        operations = [
            UpdateOne(
                {"productId": product_id, "branchId": branch_id},
                {
                    "$inc": {"quantity": delta},
                    "$set": {"updatedAt": updated_at, "isDeleted": False},
                    "$setOnInsert": {
                        "createdAt": updated_at,
                        "cost": 0,
                        "price1": 0,
                        "price2": 0,
                        "price3": 0,
                    },
                },
                upsert=True,
            )
            for product_id, delta in grouped.items()
            if delta != 0
        ]
        collection = self._collection
        await collection.bulk_write(operations, session=session)

    async def reset_quantity_for_product(
        self,
        product_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        collection = self._collection
        await collection.update_many(
            {"productId": product_id, "isDeleted": {"$ne": True}},
            {"$set": {"quantity": 0, "updatedAt": updated_at}},
            session=session,
        )
