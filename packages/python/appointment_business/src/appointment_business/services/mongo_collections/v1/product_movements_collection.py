from typing import Any

from pymongo import IndexModel

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.services import BaseMongoCollection


class ProductMovementsCollection(BaseMongoCollection):
    collection_name = "ProductMovements"

    @staticmethod
    def _branch_filter(branch_id: str) -> dict[str, Any]:
        if branch_id == ORIGIN_BRANCH_ID:
            return {
                "$or": [
                    {"branchId": ORIGIN_BRANCH_ID},
                    {"branchId": {"$exists": False}},
                ]
            }
        return {"branchId": branch_id}

    @classmethod
    def _build_filters(
        cls,
        *,
        branch_id: str | None = None,
        product_id: str | None = None,
        document_id: str | None = None,
        movement_type: str | None = None,
        sub_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        if branch_id is not None:
            query.update(cls._branch_filter(branch_id))
        if product_id is not None:
            query["productId"] = product_id
        if document_id is not None:
            query["documentId"] = document_id
        if movement_type is not None:
            query["type"] = movement_type
        if sub_type is not None:
            query["subType"] = sub_type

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
        await collection.create_indexes(
            [
                IndexModel(
                    [("id", 1)],
                    unique=True,
                    name="ux_product_movements_id",
                ),
                IndexModel(
                    [("branchId", 1), ("productId", 1), ("createdAt", -1)],
                    name="ix_product_movements_branch_product_created",
                ),
                IndexModel(
                    [("productId", 1), ("createdAt", -1)],
                    name="ix_product_movements_product_created",
                ),
                IndexModel(
                    [("type", 1), ("subType", 1), ("createdAt", -1)],
                    name="ix_product_movements_type_subtype_created",
                ),
                IndexModel(
                    [("branchId", 1), ("createdAt", -1)],
                    name="ix_product_movements_branch_created",
                ),
            ]
        )

    async def create_product_movement(
        self, product_movement: dict[str, Any], session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(product_movement, session=session)

    async def insert_many_movements(
        self, movements: list[dict[str, Any]], session: Any = None
    ) -> None:
        if not movements:
            return
        collection = self._collection
        await collection.insert_many(movements, session=session)

    async def fetch_paginated_product_movements(
        self,
        *,
        branch_id: str | None = None,
        product_id: str | None = None,
        document_id: str | None = None,
        movement_type: str | None = None,
        sub_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_filters(
            branch_id=branch_id,
            product_id=product_id,
            document_id=document_id,
            movement_type=movement_type,
            sub_type=sub_type,
            start_date=start_date,
            end_date=end_date,
        )

        cursor = collection.find(query).sort("createdAt", -1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def fetch_product_movement_by_id(
        self, product_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": product_movement_id, "isDeleted": {"$ne": True}},
            session=session,
        )
