from typing import Any

from appointment_business.services.mongo_collections.v1 import ProductsCollection


class ProductsDataSource:
    async def create_product(
        self, product: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = ProductsCollection.get_instance()
        await collection.create_product(product, session=session)
        return product

    async def get_products(
        self,
        offset: int = 0,
        limit: int | None = None,
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
    ) -> list[dict[str, Any]]:
        collection = ProductsCollection.get_instance()
        return await collection.fetch_paginated_products(
            offset,
            limit,
            product_type,
            only_inventory,
            is_active,
            category_name,
        )

    async def get_product_by_id(
        self, product_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = ProductsCollection.get_instance()
        return await collection.fetch_product_by_id(
            product_id, session=session
        )

    async def get_products_by_ids(
        self, product_ids: list[str]
    ) -> list[dict[str, Any]]:
        collection = ProductsCollection.get_instance()
        return await collection.fetch_products_by_ids(product_ids)

    async def get_legacy_account_products(
        self, limit: int, offset: int = 0
    ) -> list[dict[str, Any]]:
        collection = ProductsCollection.get_instance()
        return await collection.fetch_legacy_account_products(limit, offset)

    async def unset_account_field(
        self, product_ids: list[str], session: Any = None
    ) -> None:
        collection = ProductsCollection.get_instance()
        await collection.unset_account_field(product_ids, session=session)

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> list[dict[str, Any]]:
        collection = ProductsCollection.get_instance()
        return await collection.search_products(
            text_query,
            product_type=product_type,
            only_inventory=only_inventory,
        )

    async def update_product_by_id(
        self,
        product_id: str,
        product: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = ProductsCollection.get_instance()
        return await collection.update_product_by_id(
            product_id, product, session=session
        )

    async def delete_product_by_id(
        self, product_id: str
    ) -> dict[str, Any] | None:
        collection = ProductsCollection.get_instance()
        return await collection.delete_product_by_id(product_id)
