import re
from typing import Any

from pymongo import IndexModel, ReturnDocument

from appointment_business.services import BaseMongoCollection
from appointment_business.tools import TimeTools


class ProductsCollection(BaseMongoCollection):
    collection_name = "Products"

    @staticmethod
    def _build_product_filters(
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
        extra_conditions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {"isDeleted": {"$ne": True}}

        if only_inventory:
            query["productType"] = "item"
        elif product_type:
            query["productType"] = product_type

        if is_active is not None:
            query["isActive"] = is_active
        if category_name:
            query["categoryName"] = category_name

        if extra_conditions:
            query["$and"] = extra_conditions

        return query

    async def create_indexes(self) -> None:
        collection = self._collection
        text_index_name = "TextSearchIndex"
        desired_text_weights = {
            "name": 7,
            "brandName": 10,
            "tags": 7,
            "unitName": 5,
            "searchPrefixes": 5,
            "code": 3,
            "altCode": 3,
            "categoryName": 3,
        }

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
                IndexModel([("id", 1)], unique=True),
                IndexModel([("name", 1)]),
                IndexModel([("code", 1)]),
                IndexModel([("altCode", 1)]),
                IndexModel([("productType", 1)]),
                IndexModel([("isDeleted", 1)]),
                IndexModel(
                    [
                        ("name", "text"),
                        ("brandName", "text"),
                        ("tags", "text"),
                        ("unitName", "text"),
                        ("searchPrefixes", "text"),
                        ("code", "text"),
                        ("altCode", "text"),
                        ("categoryName", "text"),
                    ],
                    weights=desired_text_weights,
                    name=text_index_name,
                ),
            ]
        )

    async def create_product(
        self, product: dict, session: Any = None
    ) -> None:
        collection = self._collection
        await collection.insert_one(product, session=session)

    async def fetch_paginated_products(
        self,
        offset: int,
        limit: int | None,
        product_type: str | None,
        only_inventory: bool | None,
        is_active: bool | None,
        category_name: str | None,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        query = self._build_product_filters(
            product_type=product_type,
            only_inventory=only_inventory,
            is_active=is_active,
            category_name=category_name,
        )

        cursor = collection.find(query).sort("name", 1).skip(offset)
        if limit is not None:
            cursor = cursor.limit(limit)

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_product_by_id(
        self, product_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = self._collection
        return await collection.find_one(
            {"id": product_id, "isDeleted": {"$ne": True}},
            session=session,
        )

    async def fetch_products_by_ids(
        self, product_ids: list[str]
    ) -> list[dict[str, Any]]:
        collection = self._collection
        cursor = collection.find(
            {"id": {"$in": product_ids}, "isDeleted": {"$ne": True}}
        )

        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def fetch_legacy_account_products(
        self, limit: int, offset: int = 0
    ) -> list[dict[str, Any]]:
        """Products that still embed the pre-ProductAccounts ``account``."""

        collection = self._collection
        cursor = (
            collection.find(
                {
                    "isDeleted": {"$ne": True},
                    "account": {"$exists": True},
                }
            )
            .sort("id", 1)
            .skip(offset)
            .limit(limit)
        )
        result = await cursor.to_list(length=None)
        await cursor.close()
        return result

    async def unset_account_field(
        self, product_ids: list[str], session: Any = None
    ) -> None:
        if not product_ids:
            return
        collection = self._collection
        await collection.update_many(
            {"id": {"$in": product_ids}},
            {"$unset": {"account": ""}},
            session=session,
        )

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> list[dict[str, Any]]:
        collection = self._collection
        safe_query = re.escape(text_query)

        text_match = {
            "$or": [
                {
                    "$text": {
                        "$search": safe_query,
                        "$caseSensitive": False,
                        "$diacriticSensitive": False,
                    }
                },
                {
                    "code": {
                        "$regex": f"^{safe_query}",
                        "$options": "i",
                    }
                },
                {
                    "altCode": {
                        "$regex": f"^{safe_query}",
                        "$options": "i",
                    }
                },
            ]
        }

        query = self._build_product_filters(
            product_type=product_type,
            only_inventory=only_inventory,
            extra_conditions=[text_match],
        )

        pipeline = [
            {"$match": query},
            {"$addFields": {"score": {"$meta": "textScore"}}},
            {"$sort": {"score": -1, "name": 1}},
            {"$limit": 20},
            {"$project": {"score": 0}},
        ]

        cursor = await collection.aggregate(pipeline)
        result = await cursor.to_list(length=None)
        await cursor.close()

        return result

    async def update_product_by_id(
        self,
        product_id: str,
        product: dict,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = self._collection

        result = await collection.find_one_and_update(
            {"id": product_id, "isDeleted": {"$ne": True}},
            {"$set": product},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return result

    async def delete_product_by_id(
        self, product_id: str
    ) -> dict[str, Any] | None:
        collection = self._collection
        result = await collection.find_one_and_update(
            {"id": product_id, "isDeleted": {"$ne": True}},
            {
                "$set": {
                    "isDeleted": True,
                    "updatedAt": TimeTools.get_now_in_milliseconds(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return result
