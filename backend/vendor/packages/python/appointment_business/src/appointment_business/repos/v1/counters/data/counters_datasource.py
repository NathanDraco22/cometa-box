from typing import Any

from appointment_business.services.mongo_collections.v1 import CountersCollection


class CountersDataSource:
    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> dict[str, Any]:
        collection = CountersCollection.get_instance()
        return await collection.increment_counter(counter_name, session)

    async def create_counter(self, counter: dict[str, Any]) -> dict[str, Any]:
        collection = CountersCollection.get_instance()
        await collection.create_counter(counter)
        return counter

    async def get_all_counters(self) -> list[dict[str, Any]]:
        collection = CountersCollection.get_instance()
        return await collection.fetch_all_counters()

    async def get_counter_by_id(self, counter_id: str) -> dict[str, Any] | None:
        collection = CountersCollection.get_instance()
        return await collection.fetch_counter_by_id(counter_id)

    async def update_counter_by_id(
        self, counter_id: str, counter: dict[str, Any]
    ) -> dict[str, Any] | None:
        collection = CountersCollection.get_instance()
        return await collection.update_counter_by_id(counter_id, counter)

    async def delete_counter_by_id(self, counter_id: str) -> dict[str, Any] | None:
        collection = CountersCollection.get_instance()
        return await collection.delete_counter_by_id(counter_id)
