from typing import Any

from appointment_business.tools import TimeTools

from .data.counters_datasource import CountersDataSource
from .models.counter_model import (
    CounterInDb,
    CreateCounter,
    UpdateCounter,
)


class CountersRepository:
    _instance: "CountersRepository|None" = None

    def __init__(self, counters_ds: CountersDataSource):
        self.counters_ds = counters_ds

    @classmethod
    def get_instance(cls) -> "CountersRepository":
        if cls._instance is None:
            cls._instance = cls(CountersDataSource())
        return cls._instance

    async def increment_counter(
        self, counter_name: str, session: Any = None
    ) -> CounterInDb:
        result = await self.counters_ds.increment_counter(counter_name, session)
        return CounterInDb.model_validate(result)

    async def create_counter(
        self, create_counter: CreateCounter
    ) -> CounterInDb:
        new_counter = CounterInDb(
            id=create_counter.id,
            value=create_counter.value,
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
        )

        await self.counters_ds.create_counter(new_counter.model_dump())
        return new_counter

    async def get_all_counters(self) -> list[CounterInDb]:
        results = await self.counters_ds.get_all_counters()
        return [CounterInDb.model_validate(result) for result in results]

    async def get_counter_by_id(self, counter_id: str) -> CounterInDb | None:
        result = await self.counters_ds.get_counter_by_id(counter_id)

        if result is None:
            return None

        return CounterInDb.model_validate(result)

    async def update_counter_by_id(
        self, counter_id: str, counter: UpdateCounter
    ) -> CounterInDb | None:
        data = counter.model_dump(exclude_unset=True)

        if not data:
            return await self.get_counter_by_id(counter_id)

        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.counters_ds.update_counter_by_id(counter_id, data)

        if result is None:
            return None

        return CounterInDb.model_validate(result)

    async def delete_counter_by_id(
        self, counter_id: str
    ) -> CounterInDb | None:
        result = await self.counters_ds.delete_counter_by_id(counter_id)

        if result is None:
            return None

        return CounterInDb.model_validate(result)
