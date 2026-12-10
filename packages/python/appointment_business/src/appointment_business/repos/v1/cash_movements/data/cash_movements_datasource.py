from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    CashMovementsCollection,
)


class CashMovementsDataSource:
    async def create_cash_movement(
        self, cash_movement: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = CashMovementsCollection.get_instance()
        await collection.create_cash_movement(cash_movement, session=session)
        return cash_movement

    async def get_cash_movement_by_id(
        self, cash_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = CashMovementsCollection.get_instance()
        return await collection.fetch_cash_movement_by_id(
            cash_movement_id, session=session
        )

    async def get_cash_movement_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = CashMovementsCollection.get_instance()
        return await collection.fetch_cash_movement_by_doc_number(
            doc_number, session=session
        )

    async def get_cash_movements(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        limit: int | None = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = CashMovementsCollection.get_instance()
        return await collection.fetch_paginated_cash_movements(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )

    async def get_totals(
        self,
        branch_id: str | None = None,
        movement_type: str | None = None,
        created_by: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
    ):
        collection = CashMovementsCollection.get_instance()
        return await collection.get_totals(
            branch_id=branch_id,
            movement_type=movement_type,
            created_by=created_by,
            start_date=start_date,
            end_date=end_date,
        )

    async def update_cash_movement_by_id(
        self,
        cash_movement_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = CashMovementsCollection.get_instance()
        return await collection.update_cash_movement_by_id(
            cash_movement_id, data, session=session
        )

    async def soft_delete_cash_movement_by_id(
        self,
        cash_movement_id: str,
        deleted_at: int,
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = CashMovementsCollection.get_instance()
        return await collection.soft_delete_cash_movement_by_id(
            cash_movement_id, deleted_at, session=session
        )
