from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools

from ._branch_filter import apply_branch_filter


class CashMovementsCollection(BaseMongoCollection):
    collection_name = "CashMovements"

    @staticmethod
    def _build_filters(
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        apply_branch_filter(query, branch_id)
        if movement_type is not None:
            query["type"] = movement_type
        if created_by is not None:
            query["createdBy.id"] = created_by

        if start_date is not None or end_date is not None:
            date_query: dict[str, int] = {}
            if start_date is not None:
                date_query["$gte"] = start_date
            if end_date is not None:
                date_query["$lte"] = end_date
            query["createdAt"] = date_query

        return query

    async def create_indexes(self) -> None:
        collection = self._collection
        text_index_name = "TextSearchIndex"
        desired_text_weights = {"searchPrefixes": 1}

        existing_indexes = await collection.index_information()
        for idx_name, idx_info in existing_indexes.items():
            is_text_index = "weights" in idx_info or any(
                key[1] == "text" for key in idx_info.get("key", [])
            )
            if is_text_index:
                current_weights = idx_info.get("weights", {})
                if (
                    idx_name != text_index_name
                    or current_weights != desired_text_weights
                ):
                    await collection.drop_index(idx_name)

        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)],
                    unique=True,
                    name="ux_cash_movements_id",
                ),
                IndexModel(
                    [("docNumber", 1)],
                    unique=True,
                    name="ux_cash_movements_doc_number",
                ),
                IndexModel(
                    [("createdAt", -1)],
                    name="ix_cash_movements_created_at",
                ),
                IndexModel(
                    [("type", 1), ("createdAt", -1)],
                    name="ix_cash_movements_type_created",
                ),
                IndexModel(
                    [("createdBy.id", 1), ("createdAt", -1)],
                    name="ix_cash_movements_created_by_created",
                ),
                IndexModel(
                    [("branchId", 1), ("createdAt", -1)],
                    name="ix_cash_movements_branch_created",
                ),
                IndexModel(
                    [("branchId", 1), ("createdBy.id", 1), ("createdAt", -1)],
                    name="ix_cash_movements_branch_created_by_created",
                ),
                IndexModel(
                    [("searchPrefixes", "text")],
                    weights=desired_text_weights,
                    name=text_index_name,
                ),
            ]
        )

    async def create_cash_movement(
        self, cash_movement: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(cash_movement, session=session)

    async def fetch_cash_movement_by_id(
        self, cash_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": cash_movement_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_cash_movement_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"docNumber": doc_number, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_paginated_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
        )

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ):
        from appointment_business.repos.v1.cash_movements.models.cash_movement_totals_model import (
            CashMovementTotals,
        )

        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
        )

        cursor = collection.find(query, {"type": 1, "amount": 1})
        documents = await cursor.to_list(length=None)
        await cursor.close()

        total_in = 0
        total_out = 0
        count_in = 0
        count_out = 0

        for document in documents:
            amount = document.get("amount", 0)
            if document.get("type") == "in":
                total_in += amount
                count_in += 1
            elif document.get("type") == "out":
                total_out += amount
                count_out += 1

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
        collection = self._collection
        return await collection.find_one_and_update(
            {"id": cash_movement_id, "isDeleted": {"$ne": True}},
            {"$set": data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

    async def soft_delete_cash_movement_by_id(
        self,
        cash_movement_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection
        now = TimeTools.get_now_in_milliseconds()

        return await collection.find_one_and_update(
            {"id": cash_movement_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "deletedAt": deleted_at,
                    "updatedAt": now,
                }
            },
            return_document=ReturnDocument.AFTER,
            session=session,
        )
