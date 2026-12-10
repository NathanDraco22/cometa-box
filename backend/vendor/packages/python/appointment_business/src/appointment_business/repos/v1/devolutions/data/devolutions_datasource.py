from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    DevolutionsCollection,
)


class DevolutionsDataSource:
    async def create_devolution(
        self, devolution: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = DevolutionsCollection.get_instance()
        await collection.create_devolution(devolution, session=session)
        return devolution

    async def get_devolution_by_id(
        self, devolution_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = DevolutionsCollection.get_instance()
        return await collection.fetch_devolution_by_id(
            devolution_id, session=session
        )

    async def get_devolution_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = DevolutionsCollection.get_instance()
        return await collection.fetch_devolution_by_doc_number(
            doc_number, session=session
        )

    async def get_devolutions(
        self,
        branch_id: str | None = None,
        client_id: str | None = None,
        original_invoice_id: str | None = None,
        status: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = DevolutionsCollection.get_instance()
        return await collection.fetch_paginated_devolutions(
            branch_id=branch_id,
            client_id=client_id,
            original_invoice_id=original_invoice_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )

    async def get_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = DevolutionsCollection.get_instance()
        return await collection.fetch_devolutions_by_invoice(
            invoice_id, session=session
        )

    async def get_completed_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[dict[str, Any]]:
        collection = DevolutionsCollection.get_instance()
        return await collection.fetch_completed_devolutions_by_invoice(
            invoice_id, session=session
        )

    async def update_devolution_by_id(
        self,
        devolution_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = DevolutionsCollection.get_instance()
        return await collection.update_devolution_by_id(
            devolution_id, data, session=session
        )

    async def delete_devolution_by_id(
        self, devolution_id: str
    ) -> dict[str, Any] | None:
        collection = DevolutionsCollection.get_instance()
        return await collection.delete_devolution_by_id(devolution_id)
