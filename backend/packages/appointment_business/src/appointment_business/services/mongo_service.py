from __future__ import annotations

import asyncio
import os
from typing import Any, Self

from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection

from appointment_business.core.tenant import resolve_database_direct

DEFAULT_DATABASE_NAME = "appointment_db"


class MongoService:
    _instance: Self | None = None
    client: AsyncMongoClient[dict[str, Any]] | None = None

    def __new__(cls) -> Self:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @staticmethod
    def _get_uri() -> str:
        return os.getenv("MONGODB_URI") or os.getenv(
            "MONGO_URL", "mongodb://localhost:27017"
        )

    @staticmethod
    def _get_database_name() -> str:
        return os.getenv("MONGODB_DB_NAME", DEFAULT_DATABASE_NAME)

    def _get_client(self) -> AsyncMongoClient[dict[str, Any]]:
        if self.client is None:
            self.client = AsyncMongoClient(self._get_uri())
        return self.client

    async def init_service(self) -> None:
        self._get_client()
        await self.create_indexes()

    def get_collection(
        self,
        collection_name: str,
        database_name: str | None = None,
    ) -> AsyncCollection[dict[str, Any]]:
        """Resolve a collection: explicit database -> tenant context -> env."""

        target_database = resolve_database_direct(database_name)
        client = self._get_client()
        db = client.get_database(target_database)
        return db.get_collection(collection_name)

    async def list_database_names(self) -> list[str]:
        """List MongoDB database names (operational scripts only)."""

        return await self._get_client().list_database_names()

    async def list_collection_names(self, database_name: str) -> list[str]:
        """List collection names of a database (operational scripts only)."""

        database = self._get_client().get_database(database_name)
        return await database.list_collection_names()

    async def create_tenant_indexes(self, nickname: str | None = None) -> None:
        """Create every collection index for a single tenant database.

        Index creation runs in parallel. Collections receive the nickname
        explicitly so the work does not depend on the caller's context.
        """

        from appointment_business.services.mongo_collections.v1 import (
            ApiKeysCollection,
            AppointmentRequestsCollection,
            AppointmentsCollection,
            AppSettingsCollection,
            BankAccountsCollection,
            BranchesCollection,
            CashMovementsCollection,
            ClientsCollection,
            CoreSettingsCollection,
            CountersCollection,
            DevolutionsCollection,
            InvoiceCancellationRequestsCollection,
            InvoicesCollection,
            ProductAccountsCollection,
            ProductMovementsCollection,
            ProductsCollection,
            ReceiptCancellationRequestsCollection,
            ReceiptsCollection,
            UsersCollection,
        )

        collections = (
            UsersCollection,
            ClientsCollection,
            AppointmentsCollection,
            AppointmentRequestsCollection,
            BankAccountsCollection,
            CashMovementsCollection,
            CountersCollection,
            ApiKeysCollection,
            CoreSettingsCollection,
            AppSettingsCollection,
            BranchesCollection,
            ProductsCollection,
            ProductAccountsCollection,
            ProductMovementsCollection,
            InvoicesCollection,
            InvoiceCancellationRequestsCollection,
            ReceiptsCollection,
            ReceiptCancellationRequestsCollection,
            DevolutionsCollection,
        )

        await asyncio.gather(
            *(
                collection_class.get_instance(nickname).create_indexes()
                for collection_class in collections
            )
        )

    async def create_indexes(self) -> None:
        """Create indexes for the default database (single-tenant/dev mode)."""

        await self.create_tenant_indexes(None)

    async def close(self) -> None:
        if self.client is not None:
            client = self.client
            self.client = None
            try:
                await client.close()
            except RuntimeError:
                pass
