from typing import TYPE_CHECKING, Any

from appointment_business.tools import TimeTools

from .data.product_accounts_datasource import ProductAccountsDataSource
from .models.product_account_model import (
    CreateProductAccount,
    ProductAccountInDb,
    UpdateProductAccount,
)

if TYPE_CHECKING:
    from appointment_business.repos.v1.products.models.product_model import (
        QuantityAttempt,
    )



class ProductAccountsRepository:
    """Persistence for the per-branch product account.

    All write paths are idempotent on ``(productId, branchId)`` and never
    create a second account for the same branch.
    """

    _instance: "ProductAccountsRepository | None" = None

    def __init__(self, product_accounts_ds: ProductAccountsDataSource):
        self.product_accounts_ds = product_accounts_ds

    @classmethod
    def get_instance(cls) -> "ProductAccountsRepository":
        if cls._instance is None:
            cls._instance = cls(ProductAccountsDataSource())
        return cls._instance

    @staticmethod
    def _to_in_db(
        create: CreateProductAccount,
        created_at: int,
    ) -> ProductAccountInDb:
        return ProductAccountInDb(
            productId=create.productId,
            branchId=create.branchId,
            quantity=create.quantity,
            cost=create.cost,
            price1=create.price1,
            price2=create.price2,
            price3=create.price3,
            createdAt=created_at,
            updatedAt=None,
            isDeleted=False,
        )

    async def create_many(
        self,
        creates: list[CreateProductAccount],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> list[ProductAccountInDb]:
        if not creates:
            return []

        now = (
            created_at
            if created_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        accounts = [self._to_in_db(create, now) for create in creates]
        await self.product_accounts_ds.create_many_product_accounts(
            [account.model_dump() for account in accounts],
            session=session,
        )
        return accounts

    async def ensure_many(
        self,
        creates: list[CreateProductAccount],
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> int:
        """Create missing accounts without overwriting existing ones.

        Returns the actual number of inserted documents.
        """

        if not creates:
            return 0

        now = (
            created_at
            if created_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        accounts = [self._to_in_db(create, now) for create in creates]
        return await self.product_accounts_ds.bulk_upsert_product_accounts(
            [account.model_dump() for account in accounts],
            session=session,
        )

    async def get_account(
        self,
        product_id: str,
        branch_id: str,
        session: Any = None,
    ) -> ProductAccountInDb | None:
        result = await self.product_accounts_ds.get_product_account(
            product_id, branch_id, session=session
        )
        if result is None:
            return None
        return ProductAccountInDb.model_validate(result)

    async def get_accounts_by_product_ids(
        self,
        product_ids: list[str],
        branch_id: str,
        session: Any = None,
    ) -> dict[str, ProductAccountInDb]:
        results = (
            await self.product_accounts_ds.get_product_accounts_by_product_ids(
                product_ids, branch_id, session=session
            )
        )
        return {
            result["productId"]: ProductAccountInDb.model_validate(result)
            for result in results
        }

    async def get_accounts_by_product(
        self,
        product_id: str,
        session: Any = None,
    ) -> list[ProductAccountInDb]:
        results = (
            await self.product_accounts_ds.get_product_accounts_by_product(
                product_id, session=session
            )
        )
        return [
            ProductAccountInDb.model_validate(result) for result in results
        ]

    async def upsert_account(
        self,
        product_id: str,
        branch_id: str,
        update: UpdateProductAccount | None = None,
        session: Any = None,
        *,
        created_at: int | None = None,
    ) -> ProductAccountInDb:
        values = (
            update.model_dump(exclude_unset=True, exclude_none=True)
            if update is not None
            else {}
        )
        now = TimeTools.get_now_in_milliseconds()
        result = await self.product_accounts_ds.upsert_product_account(
            product_id,
            branch_id,
            values,
            now,
            created_at=created_at,
            session=session,
        )
        return ProductAccountInDb.model_validate(result)

    async def reset_quantities_for_product(
        self,
        product_id: str,
        session: Any = None,
        *,
        updated_at: int | None = None,
    ) -> None:
        now = (
            updated_at
            if updated_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        await self.product_accounts_ds.reset_quantity_for_product(
            product_id, now, session=session
        )

    async def increment_quantity(
        self,
        product_id: str,
        branch_id: str,
        delta: int,
        session: Any = None,
        *,
        updated_at: int | None = None,
    ) -> ProductAccountInDb | None:
        now = (
            updated_at
            if updated_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        result = await self.product_accounts_ds.increment_quantity(
            product_id,
            branch_id,
            delta,
            now,
            session=session,
        )
        if result is None:
            return None
        return ProductAccountInDb.model_validate(result)

    async def apply_quantity_attempts(
        self,
        attempts: list["QuantityAttempt"],
        branch_id: str,
        updated_at: int,
        session: Any = None,
    ) -> None:
        payload = [
            attempt.model_dump() for attempt in attempts if attempt.delta != 0
        ]
        if not payload:
            return

        await self.product_accounts_ds.apply_quantity_attempts(
            payload,
            branch_id,
            updated_at,
            session=session,
        )
