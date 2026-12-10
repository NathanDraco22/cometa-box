from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementInDb,
    ProductMovementsRepository,
)
from appointment_business.services.mongo_collections.v1.product_movements_collection import (
    ProductMovementsCollection,
)


class FakeProductMovementsDataSource:
    def __init__(
        self, documents: list[dict[str, Any]] | None = None
    ) -> None:
        self.documents: list[dict[str, Any]] = deepcopy(documents or [])
        self.insert_many_calls: list[dict[str, Any]] = []
        self.query_calls: list[dict[str, Any]] = []

    async def create_product_movement(
        self, product_movement: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        self.documents.append(deepcopy(product_movement))
        return product_movement

    async def insert_many_movements(
        self, movements: list[dict[str, Any]], session: Any = None
    ) -> list[dict[str, Any]]:
        self.insert_many_calls.append(
            {"movements": deepcopy(movements), "session": session}
        )
        self.documents.extend(deepcopy(movements))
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
        self.query_calls.append(
            {
                "branch_id": branch_id,
                "product_id": product_id,
                "document_id": document_id,
                "movement_type": movement_type,
                "sub_type": sub_type,
                "start_date": start_date,
                "end_date": end_date,
                "limit": limit,
                "offset": offset,
            }
        )
        filtered: list[dict[str, Any]] = []
        for doc in self.documents:
            if doc.get("isDeleted"):
                continue
            if branch_id is not None:
                doc_branch = doc.get("branchId")
                if branch_id == ORIGIN_BRANCH_ID:
                    if doc_branch not in (ORIGIN_BRANCH_ID, None):
                        continue
                elif doc_branch != branch_id:
                    continue
            if product_id is not None and doc.get("productId") != product_id:
                continue
            if document_id is not None and doc.get("documentId") != document_id:
                continue
            if movement_type is not None and doc.get("type") != movement_type:
                continue
            if sub_type is not None and doc.get("subType") != sub_type:
                continue
            if start_date is not None and doc.get("createdAt", 0) < start_date:
                continue
            if end_date is not None and doc.get("createdAt", 0) > end_date:
                continue
            filtered.append(deepcopy(doc))

        filtered.sort(key=lambda item: item["createdAt"], reverse=True)
        end = None if limit is None else offset + limit
        return filtered[offset:end]

    async def get_product_movement_by_id(
        self, product_movement_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        for doc in self.documents:
            if doc.get("id") == product_movement_id and not doc.get("isDeleted"):
                return deepcopy(doc)
        return None


def test_create_product_movement_model_defaults_and_validation() -> None:
    movement = CreateProductMovement(
        productId="P1",
        productName="Crema",
        type="in",
        subType="add",
        quantity=3,
    )

    assert movement.branchId == ORIGIN_BRANCH_ID
    assert movement.documentId is None

    with pytest.raises(ValidationError):
        CreateProductMovement(
            productId="P1",
            type="out",
            subType="remove",
            quantity=0,
        )


@pytest.mark.asyncio
async def test_product_movements_repository_create_batch_and_filters() -> None:
    ds = FakeProductMovementsDataSource()
    repo = ProductMovementsRepository(ds)  # type: ignore[arg-type]

    single = await repo.create_product_movement(
        CreateProductMovement(
            branchId="BR-0001",
            documentId=None,
            productId="P1",
            productName="Crema",
            type="in",
            subType="add",
            quantity=5,
        ),
        created_at=100,
    )
    batch = await repo.create_movements_batch(
        [
            CreateProductMovement(
                branchId=ORIGIN_BRANCH_ID,
                documentId="FAC-000001",
                productId="P1",
                productName="Crema",
                type="out",
                subType="invoice",
                quantity=2,
            ),
            CreateProductMovement(
                branchId="BR-0001",
                documentId="FAC-000002",
                productId="P2",
                productName="Aceite",
                type="out",
                subType="invoice",
                quantity=1,
            ),
        ],
        session="S1",
        created_at=200,
    )

    assert isinstance(single, ProductMovementInDb)
    assert len(batch) == 2
    assert len(ds.insert_many_calls) == 1
    assert ds.insert_many_calls[0]["session"] == "S1"

    found = await repo.get_product_movements(
        branch_id="BR-0001",
        product_id="P1",
        movement_type="in",
        sub_type="add",
        start_date=50,
        end_date=150,
    )
    assert [m.id for m in found] == [single.id]

    by_id = await repo.get_product_movement_by_id(batch[0].id)
    assert by_id is not None
    assert by_id.documentId == "FAC-000001"


@pytest.mark.asyncio
async def test_product_movements_repository_empty_batch_skips_datasource() -> None:
    ds = FakeProductMovementsDataSource()
    repo = ProductMovementsRepository(ds)  # type: ignore[arg-type]

    result = await repo.create_movements_batch([])

    assert result == []
    assert ds.insert_many_calls == []


@pytest.mark.asyncio
async def test_product_movements_collection_queries_and_indexes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeCursor:
        def __init__(self, docs: list[dict[str, Any]]) -> None:
            self._docs = docs
            self._sort: tuple[str, int] | None = None
            self._skip = 0
            self._limit: int | None = None

        def sort(self, field: str, direction: int) -> "FakeCursor":
            self._sort = (field, direction)
            return self

        def skip(self, offset: int) -> "FakeCursor":
            self._skip = offset
            return self

        def limit(self, value: int) -> "FakeCursor":
            self._limit = value
            return self

        async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
            items = list(self._docs)
            if self._sort is not None:
                field, direction = self._sort
                items.sort(
                    key=lambda item: item.get(field, 0),
                    reverse=direction < 0,
                )
            end = None if self._limit is None else self._skip + self._limit
            return items[self._skip : end]

        async def close(self) -> None:
            return None

    class FakeCollection:
        def __init__(self) -> None:
            self.find_queries: list[dict[str, Any]] = []
            self.insert_many_calls: list[tuple[list[dict[str, Any]], Any]] = []
            self.created_indexes: list[Any] = []
            self.rows = [
                {
                    "id": "M1",
                    "productId": "P1",
                    "productName": "Crema",
                    "type": "in",
                    "subType": "add",
                    "quantity": 2,
                    "createdAt": 100,
                    "isDeleted": False,
                },
                {
                    "id": "M2",
                    "branchId": ORIGIN_BRANCH_ID,
                    "documentId": "FAC-000001",
                    "productId": "P1",
                    "productName": "Crema",
                    "type": "out",
                    "subType": "invoice",
                    "quantity": 1,
                    "createdAt": 200,
                    "isDeleted": False,
                },
                {
                    "id": "M3",
                    "branchId": "BR-0001",
                    "documentId": "FAC-000002",
                    "productId": "P1",
                    "productName": "Crema",
                    "type": "out",
                    "subType": "invoice",
                    "quantity": 3,
                    "createdAt": 300,
                    "isDeleted": False,
                },
            ]

        def find(self, query: dict[str, Any]) -> FakeCursor:
            self.find_queries.append(deepcopy(query))
            matched = []
            for row in self.rows:
                if "$or" in query:
                    if row.get("branchId") not in (ORIGIN_BRANCH_ID, None):
                        continue
                elif "branchId" in query and row.get("branchId") != query["branchId"]:
                    continue
                if "productId" in query and row.get("productId") != query["productId"]:
                    continue
                if (
                    "documentId" in query
                    and row.get("documentId") != query["documentId"]
                ):
                    continue
                matched.append(deepcopy(row))
            return FakeCursor(matched)

        async def insert_many(
            self, movements: list[dict[str, Any]], session: Any = None
        ) -> None:
            self.insert_many_calls.append((deepcopy(movements), session))

        async def create_indexes(self, indexes: list[Any]) -> None:
            self.created_indexes.extend(indexes)

    fake_mongo = FakeCollection()
    collection = ProductMovementsCollection()
    monkeypatch.setattr(
        ProductMovementsCollection,
        "_collection",
        property(lambda self: fake_mongo),
    )

    origin_results = await collection.fetch_paginated_product_movements(
        branch_id=ORIGIN_BRANCH_ID,
        product_id="P1",
    )
    assert [row["id"] for row in origin_results] == ["M2", "M1"]
    assert fake_mongo.find_queries[-1]["$or"] == [
        {"branchId": ORIGIN_BRANCH_ID},
        {"branchId": {"$exists": False}},
    ]

    await collection.insert_many_movements([{"id": "M4"}], session="S2")
    assert fake_mongo.insert_many_calls == [([{"id": "M4"}], "S2")]

    await collection.create_indexes()
    index_keys = [list(idx.document["key"].items()) for idx in fake_mongo.created_indexes]
    assert [("id", 1)] in index_keys
    assert [("branchId", 1), ("productId", 1), ("createdAt", -1)] in index_keys
    assert [("productId", 1), ("createdAt", -1)] in index_keys
    assert [("type", 1), ("subType", 1), ("createdAt", -1)] in index_keys
    assert [("branchId", 1), ("createdAt", -1)] in index_keys
    assert all(
        "documentId" not in dict(keys) for keys in index_keys
    )
