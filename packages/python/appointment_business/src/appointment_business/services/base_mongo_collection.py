from __future__ import annotations

from typing import Any, Self

from pymongo.asynchronous.collection import AsyncCollection

from appointment_business.core.tenant import resolve_database_direct
from appointment_business.services.mongo_service import MongoService


class BaseMongoCollection:
    """Base class for MongoDB collections with per-tenant resolution.

    A collection never stores the PyMongo handle in ``__init__``: the database
    depends on the current request context, so the handle is resolved lazily by
    the ``_collection`` property. Instances are cached **per database name** in
    ``_instances`` (one dict per subclass), which keeps tenant isolation while
    avoiding object churn.

    This is the multi-tenant replacement for the old single-tenant pattern that
    cached ``self._collection`` during construction.
    """

    collection_name: str = ""
    _instances: dict[str, Any]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        cls._instances = {}

    def __init__(self, nickname: str = "") -> None:
        self.nickname = nickname

    @property
    def _collection(self) -> AsyncCollection[dict[str, Any]]:
        target_database = resolve_database_direct(self.nickname or None)
        return MongoService().get_collection(
            self.collection_name, database_name=target_database
        )

    @classmethod
    def get_instance(cls, nickname: str | None = None) -> Self:
        """Return the cached instance for a database.

        ``nickname`` defaults to the current tenant context and, when there is
        no context, to the environment default. Passing an explicit nickname is
        how provisioning/index creation targets a specific tenant.
        """

        target_nickname = resolve_database_direct(nickname)

        if not hasattr(cls, "_instances"):
            cls._instances = {}

        if target_nickname not in cls._instances:
            cls._instances[target_nickname] = cls(nickname=target_nickname)

        return cls._instances[target_nickname]  # type: ignore[no-any-return]

    async def create_indexes(self) -> None:
        """Hook for subclasses to declare their MongoDB indexes."""
