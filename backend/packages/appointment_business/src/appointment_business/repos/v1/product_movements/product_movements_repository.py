from typing import Any

from appointment_business.core.branches import BranchResolver
from appointment_business.tools import TimeTools, UuidTool

from .data.product_movements_datasource import ProductMovementsDataSource
from .models.product_movement_model import (
    CreateProductMovement,
    ProductMovementInDb,
)


class ProductMovementsRepository:
    _instance: "ProductMovementsRepository | None" = None

    def __init__(
        self,
        product_movements_ds: ProductMovementsDataSource,
        branch_resolver: BranchResolver | None = None,
    ):
        self.product_movements_ds = product_movements_ds
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    @classmethod
    def get_instance(cls) -> "ProductMovementsRepository":
        if cls._instance is None:
            cls._instance = cls(ProductMovementsDataSource())
        return cls._instance

    async def create_product_movement(
        self,
        create: CreateProductMovement,
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> ProductMovementInDb:
        now = (
            created_at
            if created_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        movement = ProductMovementInDb(
            id=UuidTool.generate_uuid(),
            createdAt=now,
            updatedAt=None,
            isDeleted=False,
            **create.model_dump(),
        )
        await self.product_movements_ds.create_product_movement(
            movement.model_dump(), session=session
        )
        return movement

    async def create_movements_batch(
        self,
        creates: list[CreateProductMovement],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[ProductMovementInDb]:
        if not creates:
            return []

        now = (
            created_at
            if created_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        movements = [
            ProductMovementInDb(
                id=UuidTool.generate_uuid(),
                createdAt=now,
                updatedAt=None,
                isDeleted=False,
                **create.model_dump(),
            )
            for create in creates
        ]
        await self.product_movements_ds.insert_many_movements(
            [movement.model_dump() for movement in movements],
            session=session,
        )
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
    ) -> list[ProductMovementInDb]:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)
        results = await self.product_movements_ds.get_product_movements(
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
        return [ProductMovementInDb.model_validate(result) for result in results]

    async def get_product_movement_by_id(
        self, product_movement_id: str, session: Any = None
    ) -> ProductMovementInDb | None:
        result = await self.product_movements_ds.get_product_movement_by_id(
            product_movement_id, session=session
        )
        if result is None:
            return None
        return ProductMovementInDb.model_validate(result)
