from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    ProductMovementsCollection,
)


class ProductMovementsDataSource:
    async def create_product_movement(
        self, product_movement: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = ProductMovementsCollection.get_instance()
        await collection.create_product_movement(
            product_movement, session=session
        )
        return product_movement

    async def insert_many_movements(
        self, movements: list[dict[str, Any]], session: Any = None
    ) -> list[dict[str, Any]]:
        if not movements:
            return []
        collection = ProductMovementsCollection.get_instance()
        await collection.insert_many_movements(movements, session=session)
        return movements

    async def get_product_movements(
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
        collection = ProductMovementsCollection.get_instance()
        return await collection.fetch_paginated_product_movements(
            branch_id=branch_id,
            product_id=product_id,
            document_id=document_id,
            movement_type=movement_type,
            sub_type=sub_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )

    async def get_product_movement_by_id(
        self, product_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ProductMovementsCollection.get_instance()
        return await collection.fetch_product_movement_by_id(
            product_movement_id, session=session
        )
