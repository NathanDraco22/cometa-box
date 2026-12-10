from typing import Any

from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.products import ProductPolicy
from appointment_business.core.tenant import appointmentCtx
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.branches import (
    BranchesRepository,
    BranchInDb,
)
from appointment_business.repos.v1.product_accounts import (
    CreateProductAccount,
    ProductAccountInDb,
    ProductAccountsRepository,
)
from appointment_business.repos.v1.product_accounts import (
    UpdateProductAccount as UpdateProductAccountFields,
)
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementsRepository,
)
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.products_datasource import ProductsDataSource
from .models.product_model import (
    CreateProduct,
    ProductAccount,
    ProductInDb,
    QuantityAttempt,
    UpdateProduct,
)


class ProductsRepository:
    _instance: "ProductsRepository|None" = None

    def __init__(
        self,
        products_ds: ProductsDataSource,
        app_settings_repo: AppSettingsRepository | None = None,
        product_movements_repo: ProductMovementsRepository | None = None,
        branches_repo: BranchesRepository | None = None,
        product_accounts_repo: ProductAccountsRepository | None = None,
    ):
        self.products_ds = products_ds
        self.app_settings_repo = (
            app_settings_repo
            if app_settings_repo is not None
            else AppSettingsRepository.get_instance()
        )
        self.product_movements_repo = (
            product_movements_repo
            if product_movements_repo is not None
            else ProductMovementsRepository.get_instance()
        )
        self.branches_repo = (
            branches_repo
            if branches_repo is not None
            else BranchesRepository.get_instance()
        )
        self.product_accounts_repo = (
            product_accounts_repo
            if product_accounts_repo is not None
            else ProductAccountsRepository.get_instance()
        )

    @classmethod
    def get_instance(cls) -> "ProductsRepository":
        if cls._instance is None:
            cls._instance = cls(ProductsDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(product: dict) -> list[str]:
        tags = product.get("tags") or []
        return SearchTools.generate_prefixes(
            product.get("name"),
            product.get("code"),
            product.get("altCode"),
            product.get("brandName"),
            product.get("categoryName"),
            product.get("unitName"),
            " ".join(tags) if tags else None,
        )

    @staticmethod
    def _policy_from_document(
        product: ProductInDb,
    ) -> ProductPolicy:
        return ProductPolicy(
            product_type=product.productType,
            quantity=product.account.quantity,
            cost=product.account.cost,
            price1=product.account.price1,
            price2=product.account.price2,
            price3=product.account.price3,
        )

    @staticmethod
    def _active_branch_id() -> str:
        return appointmentCtx.get().branchId or ORIGIN_BRANCH_ID

    async def _require_active_branch(self) -> BranchInDb:
        branch_id = self._active_branch_id()
        branch = await self.branches_repo.get_branch_by_id(branch_id)
        if branch is None:
            raise NotFoundException("BRANCH_NOT_FOUND")
        return branch

    @staticmethod
    def _embedded_account(
        account: ProductAccountInDb | None,
    ) -> ProductAccount:
        if account is None:
            return ProductAccount()
        return ProductAccount(
            quantity=account.quantity,
            cost=account.cost,
            price1=account.price1,
            price2=account.price2,
            price3=account.price3,
        )

    @classmethod
    def _with_account(
        cls,
        product: ProductInDb,
        account: ProductAccountInDb | None,
    ) -> ProductInDb:
        return product.model_copy(
            update={"account": cls._embedded_account(account)}
        )

    async def _attach_accounts(
        self,
        products: list[ProductInDb],
        branch_id: str | None = None,
        session: Any = None,
    ) -> list[ProductInDb]:
        if not products:
            return []

        target_branch = branch_id or self._active_branch_id()
        accounts = await self.product_accounts_repo.get_accounts_by_product_ids(
            [product.id for product in products],
            target_branch,
            session=session,
        )
        return [
            self._with_account(product, accounts.get(product.id))
            for product in products
        ]

    async def create_product(
        self, create: CreateProduct, session: Any = None
    ) -> ProductInDb:
        settings = await self.app_settings_repo.get_or_create_settings()

        policy = ProductPolicy(
            product_type=create.productType,
            quantity=create.account.quantity,
            cost=create.account.cost,
            price1=create.account.price1,
            price2=create.account.price2,
            price3=create.account.price3,
        )
        decision = policy.validate_creation(settings)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "PRODUCTS_MODULE_DISABLED",
                decision.reason,
            )

        active_branch_id = self._active_branch_id()
        branches = await self.branches_repo.get_all_branches()
        active_branch = next(
            (
                branch
                for branch in branches
                if branch.id == active_branch_id
            ),
            None,
        )
        if active_branch is None:
            raise NotFoundException("BRANCH_NOT_FOUND")

        data = create.model_dump(exclude={"account"})
        active_account = ProductAccount(
            quantity=policy.effective_quantity(create.account.quantity),
            cost=create.account.cost,
            price1=create.account.price1,
            price2=create.account.price2,
            price3=create.account.price3,
        )
        now = TimeTools.get_now_in_milliseconds()

        new_product = ProductInDb(
            id=UuidTool.generate_uuid(),
            createdAt=now,
            updatedAt=None,
            searchPrefixes=self._build_search_prefixes(data),
            account=active_account,
            **data,
        )

        await self.products_ds.create_product(
            new_product.model_dump(exclude={"account"}),
            session=session,
        )

        creates = [
            CreateProductAccount(
                productId=new_product.id,
                branchId=branch.id,
                quantity=(
                    active_account.quantity
                    if branch.id == active_branch.id
                    else 0
                ),
                cost=(
                    active_account.cost
                    if branch.id == active_branch.id
                    else 0
                ),
                price1=(
                    active_account.price1
                    if branch.id == active_branch.id
                    else 0
                ),
                price2=(
                    active_account.price2
                    if branch.id == active_branch.id
                    else 0
                ),
                price3=(
                    active_account.price3
                    if branch.id == active_branch.id
                    else 0
                ),
            )
            for branch in branches
        ]

        await self.product_accounts_repo.create_many(
            creates,
            session=session,
            created_at=now,
        )
        return new_product

    async def get_products(
        self,
        offset: int = 0,
        limit: int | None = None,
        product_type: str | None = None,
        only_inventory: bool | None = None,
        is_active: bool | None = None,
        category_name: str | None = None,
    ) -> list[ProductInDb]:
        results = await self.products_ds.get_products(
            offset=offset,
            limit=limit,
            product_type=product_type,
            only_inventory=only_inventory,
            is_active=is_active,
            category_name=category_name,
        )
        products = [
            ProductInDb.model_validate(result) for result in results
        ]
        return await self._attach_accounts(products)

    async def search_products(
        self,
        text_query: str,
        product_type: str | None = None,
        only_inventory: bool | None = None,
    ) -> list[ProductInDb]:
        results = await self.products_ds.search_products(
            text_query,
            product_type=product_type,
            only_inventory=only_inventory,
        )
        products = [
            ProductInDb.model_validate(result) for result in results
        ]
        return await self._attach_accounts(products)

    async def get_product_by_id(
        self, product_id: str, session: Any = None
    ) -> ProductInDb | None:
        result = (
            await self.products_ds.get_product_by_id(
                product_id, session=session
            )
            if session is not None
            else await self.products_ds.get_product_by_id(product_id)
        )

        if result is None:
            return None

        product = ProductInDb.model_validate(result)
        account = await self.product_accounts_repo.get_account(
            product_id,
            self._active_branch_id(),
            session=session,
        )
        return self._with_account(product, account)

    async def get_products_by_ids(
        self, product_ids: list[str]
    ) -> list[ProductInDb]:
        results = await self.products_ds.get_products_by_ids(product_ids)
        products = [
            ProductInDb.model_validate(result) for result in results
        ]
        return await self._attach_accounts(products)

    async def update_product_by_id(
        self,
        product_id: str,
        update: UpdateProduct,
        session: Any = None,
    ) -> ProductInDb | None:
        existing_product = await self.get_product_by_id(
            product_id, session=session
        )
        if existing_product is None:
            return None

        data = update.model_dump(exclude_unset=True)
        account_data = data.pop("account", None)

        account_fields: UpdateProductAccountFields | None = None
        if account_data:
            account_fields = UpdateProductAccountFields.model_validate(
                account_data
            )

        effective_product_type = data.get(
            "productType", existing_product.productType
        )
        if effective_product_type != "item":
            force_zero = (
                account_fields.model_copy(update={"quantity": 0})
                if account_fields is not None
                else None
            )
            account_fields = force_zero

        branch: BranchInDb | None = None
        if account_fields is not None:
            branch = await self._require_active_branch()

        if (
            existing_product.productType != "item"
            and effective_product_type == "item"
        ):
            settings = await self.app_settings_repo.get_or_create_settings()
            policy = ProductPolicy(
                product_type="item",
                quantity=existing_product.account.quantity,
            )
            decision = policy.validate_creation(settings)
            if not decision.allowed:
                raise BusinessRuleException(
                    decision.code or "PRODUCTS_MODULE_DISABLED",
                    decision.reason,
                )

        merged = {
            **existing_product.model_dump(exclude={"account"}),
            **data,
        }
        data["searchPrefixes"] = self._build_search_prefixes(merged)
        now = TimeTools.get_now_in_milliseconds()
        data["updatedAt"] = now

        result = (
            await self.products_ds.update_product_by_id(
                product_id, data, session=session
            )
            if session is not None
            else await self.products_ds.update_product_by_id(product_id, data)
        )

        if result is None:
            return None

        if effective_product_type != "item" and (
            existing_product.productType == "item"
            or account_fields is not None
        ):
            await self.product_accounts_repo.reset_quantities_for_product(
                product_id,
                session=session,
                updated_at=now,
            )

        if account_fields is not None and branch is not None:
            await self.product_accounts_repo.upsert_account(
                product_id,
                branch.id,
                account_fields,
                session=session,
                created_at=now,
            )

        updated_product = ProductInDb.model_validate(result)
        account = await self.product_accounts_repo.get_account(
            product_id,
            self._active_branch_id(),
            session=session,
        )
        return self._with_account(updated_product, account)

    async def adjust_stock(
        self,
        product_id: str,
        delta: int,
        session: Any = None,
    ) -> ProductInDb | None:
        branch = await self._require_active_branch()
        existing_product = await self.get_product_by_id(
            product_id, session=session
        )
        if existing_product is None:
            return None

        policy = self._policy_from_document(existing_product)
        decision = policy.validate_stock_adjustment(delta)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "INSUFFICIENT_STOCK",
                decision.reason,
            )

        now = TimeTools.get_now_in_milliseconds()
        account = await self.product_accounts_repo.increment_quantity(
            product_id,
            branch.id,
            delta,
            session=session,
            updated_at=now,
        )
        if account is None:
            raise BusinessRuleException(
                "INSUFFICIENT_STOCK",
                (
                    "El ajuste dejaría el stock en negativo por un cambio "
                    "concurrente en la sucursal."
                ),
            )

        updated_product = self._with_account(existing_product, account)

        if delta != 0:
            await self.product_movements_repo.create_product_movement(
                CreateProductMovement(
                    branchId=branch.id,
                    documentId=None,
                    productId=updated_product.id,
                    productName=updated_product.name,
                    type="in" if delta > 0 else "out",
                    subType="add" if delta > 0 else "remove",
                    quantity=abs(delta),
                ),
                session=session,
                created_at=now,
            )

        return updated_product

    async def apply_quantity_attempts(
        self,
        attempts: list[QuantityAttempt],
        branch_id: str,
        updated_at: int | None = None,
        session: Any = None,
    ) -> None:
        effective_updated_at = (
            updated_at
            if updated_at is not None
            else TimeTools.get_now_in_milliseconds()
        )
        await self.product_accounts_repo.apply_quantity_attempts(
            attempts,
            branch_id,
            effective_updated_at,
            session=session,
        )

    async def delete_product_by_id(
        self, product_id: str
    ) -> ProductInDb | None:
        result = await self.products_ds.delete_product_by_id(product_id)

        if result is None:
            return None

        product = ProductInDb.model_validate(result)
        account = await self.product_accounts_repo.get_account(
            product_id,
            self._active_branch_id(),
        )
        return self._with_account(product, account)

    @staticmethod
    def _legacy_int(account: dict, key: str) -> tuple[int, bool]:
        value = account.get(key, 0)
        try:
            return int(value), False
        except (TypeError, ValueError):
            return 0, True

    @classmethod
    def _legacy_account_values(
        cls, legacy: dict
    ) -> tuple[dict[str, int], int]:
        """Return normalized account values and how many fields changed.

        ``quantity`` keeps negative values (oversold stock is valid). Cost and
        prices are clamped to zero because the persisted account model keeps
        them non-negative.
        """

        values: dict[str, int] = {}
        normalized = 0

        quantity, quantity_normalized = cls._legacy_int(legacy, "quantity")
        values["quantity"] = quantity
        normalized += int(quantity_normalized)

        for key in ("cost", "price1", "price2", "price3"):
            value, invalid = cls._legacy_int(legacy, key)
            if value < 0:
                value = 0
                invalid = True
            values[key] = value
            normalized += int(invalid)

        return values, normalized

    async def backfill_branch_accounts(
        self,
        branch_id: str,
        batch_size: int = 500,
    ) -> int:
        """Create zero-value accounts for a new branch.

        Idempotent: ``ensure_many`` only inserts missing keys, so running it
        twice never overwrites an existing quantity.
        """

        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        created = 0
        offset = 0
        now = TimeTools.get_now_in_milliseconds()

        while True:
            products = await self.products_ds.get_products(
                offset=offset, limit=batch_size
            )
            if not products:
                break

            creates = [
                CreateProductAccount(
                    productId=product["id"],
                    branchId=branch_id,
                )
                for product in products
            ]
            created += await self.product_accounts_repo.ensure_many(
                creates, created_at=now
            )
            offset += len(products)

            if len(products) < batch_size:
                break

        return created

    async def migrate_legacy_product_accounts(
        self,
        session: Any = None,
        batch_size: int = 200,
        dry_run: bool = False,
    ) -> dict[str, int]:
        """Move the embedded ``Product.account`` into ``ProductAccounts``.

        - The embedded values go to ``ORIGIN_BRANCH``.
        - Every other branch gets a zero-value account.
        - ``account`` is removed from ``Products`` after the accounts exist.

        The operation is idempotent: missing accounts are inserted with
        ``$setOnInsert`` and products without an embedded account are skipped.
        """

        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        branches = await self.branches_repo.get_all_branches()
        other_branch_ids = [
            branch.id
            for branch in branches
            if branch.id != ORIGIN_BRANCH_ID
        ]
        now = TimeTools.get_now_in_milliseconds()
        migrated_products = 0
        migrated_accounts = 0
        normalized_fields = 0

        if dry_run:
            offset = 0
            while True:
                products = (
                    await self.products_ds.get_legacy_account_products(
                        limit=batch_size, offset=offset
                    )
                )
                if not products:
                    break
                for product in products:
                    _, normalized = self._legacy_account_values(
                        product.get("account") or {}
                    )
                    normalized_fields += normalized
                migrated_products += len(products)
                migrated_accounts += len(products) * (
                    1 + len(other_branch_ids)
                )
                offset += len(products)
            return {
                "products": migrated_products,
                "accounts": migrated_accounts,
                "normalized_fields": normalized_fields,
            }

        # Products lose ``account`` as they are processed, so the next page is
        # always requested from offset 0.
        while True:
            products = await self.products_ds.get_legacy_account_products(
                limit=batch_size, offset=0
            )
            if not products:
                break

            creates: list[CreateProductAccount] = []
            for product in products:
                legacy = product.get("account") or {}
                values, normalized = self._legacy_account_values(legacy)
                normalized_fields += normalized
                creates.append(
                    CreateProductAccount(
                        productId=product["id"],
                        branchId=ORIGIN_BRANCH_ID,
                        **values,
                    )
                )
                creates.extend(
                    CreateProductAccount(
                        productId=product["id"],
                        branchId=branch_id,
                    )
                    for branch_id in other_branch_ids
                )

            await self.product_accounts_repo.ensure_many(
                creates,
                session=session,
                created_at=now,
            )
            await self.products_ds.unset_account_field(
                [product["id"] for product in products],
                session=session,
            )

            migrated_products += len(products)
            migrated_accounts += len(creates)

        return {
            "products": migrated_products,
            "accounts": migrated_accounts,
            "normalized_fields": normalized_fields,
        }
