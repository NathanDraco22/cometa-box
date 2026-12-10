from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.core.policies.invoices import InvoiceTotalsPolicy
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.common.models import ClientInfo, UserInfo
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.repos.v1.invoices import InvoicesRepository
from appointment_business.repos.v1.products import ProductsRepository
from appointment_business.repos.v1.users.models.user_model import UserInDb
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.devolutions_datasource import DevolutionsDataSource
from .models.devolution_model import (
    CreateDevolution,
    DevolutionInDb,
    UpdateDevolution,
)


class DevolutionsRepository:
    _instance: "DevolutionsRepository|None" = None

    def __init__(
        self,
        devolutions_ds: DevolutionsDataSource,
        invoices_repo: InvoicesRepository | None = None,
        products_repo: ProductsRepository | None = None,
        counters_repo: CountersRepository | None = None,
        app_settings_repo: AppSettingsRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ):
        self.devolutions_ds = devolutions_ds
        self.invoices_repo = (
            invoices_repo
            if invoices_repo is not None
            else InvoicesRepository.get_instance()
        )
        self.products_repo = (
            products_repo
            if products_repo is not None
            else ProductsRepository.get_instance()
        )
        self.counters_repo = (
            counters_repo
            if counters_repo is not None
            else CountersRepository.get_instance()
        )
        self.app_settings_repo = (
            app_settings_repo
            if app_settings_repo is not None
            else AppSettingsRepository.get_instance()
        )
        self.branch_resolver = (
            branch_resolver
            if branch_resolver is not None
            else BranchResolver.get_instance()
        )

    async def _validate_branch_query(self, branch_id: str | None) -> None:
        if branch_id:
            await self.branch_resolver.validate_branch_exists(branch_id)

    @classmethod
    def get_instance(cls) -> "DevolutionsRepository":
        if cls._instance is None:
            cls._instance = cls(DevolutionsDataSource())
        return cls._instance

    @staticmethod
    def _client_info(client: Any) -> ClientInfo:
        return ClientInfo(
            id=client.id,
            fullName=client.fullName,
            phone=client.phone,
            email=client.email,
        )

    @staticmethod
    def _user_info(user: UserInDb) -> UserInfo:
        return UserInfo(
            id=user.id,
            username=user.username,
            fullName=user.fullName,
        )

    @staticmethod
    def _build_search_prefixes(
        doc_number: str,
        original_invoice_doc_number: str,
        client_info: ClientInfo,
    ) -> list[str]:
        return SearchTools.generate_prefixes(
            doc_number,
            original_invoice_doc_number,
            client_info.fullName,
        )

    async def create_devolution(
        self,
        create: CreateDevolution,
        created_by: UserInDb,
        session: Any = None,
    ) -> DevolutionInDb:
        requested_branch = (
            create.branchId if "branchId" in create.model_fields_set else None
        )
        branch_id = await self.branch_resolver.resolve(requested_branch)

        invoice = await self.invoices_repo.get_invoice_by_id(
            create.originalInvoiceId, session=session
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")
        if invoice.status != "completed":
            raise BusinessRuleException(
                "DEVOLUTION_INVOICE_NOT_COMPLETED",
                "Solo se pueden devolver ítems de una factura completada "
                f"(estado actual: {invoice.status}).",
            )
        branch_decision = BranchPolicy.validate_branch_match(
            document_branch_id=branch_id,
            related_branch_id=invoice.branchId,
        )
        if not branch_decision.allowed:
            raise BusinessRuleException(
                branch_decision.code or "BRANCH_MISMATCH",
                branch_decision.reason,
            )

        client = await self.invoices_repo.clients_repo.get_client_by_id(
            create.clientId
        )
        if client is None:
            raise NotFoundException("CLIENT_NOT_FOUND")

        settings = await self.app_settings_repo.get_or_create_settings()
        items = InvoiceTotalsPolicy.normalize_sale_items(
            create.returnedItems, settings.taxRate
        )
        total_cost = sum(item.cost * item.quantity for item in items)
        total = sum(item.total for item in items)

        doc_number = await CounterManager(self.counters_repo).next_number(
            "devolution", prefix="DEV-", width=6, session=session
        )
        client_info = self._client_info(client)

        new_devolution = DevolutionInDb(
            id=UuidTool.generate_uuid(),
            branchId=branch_id,
            docNumber=doc_number,
            clientId=client.id,
            clientInfo=client_info,
            originalInvoiceId=invoice.id,
            originalInvoiceDocNumber=invoice.docNumber,
            returnedItems=items,
            description=create.description,
            status=create.status,
            totalCost=total_cost,
            total=total,
            createdBy=self._user_info(created_by),
            searchPrefixes=self._build_search_prefixes(
                doc_number,
                invoice.docNumber,
                client_info,
            ),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
        )

        if session is None:
            await self.devolutions_ds.create_devolution(
                new_devolution.model_dump()
            )
        else:
            await self.devolutions_ds.create_devolution(
                new_devolution.model_dump(), session=session
            )

        return new_devolution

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
    ) -> list[DevolutionInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.devolutions_ds.get_devolutions(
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
        return [DevolutionInDb.model_validate(result) for result in results]

    async def get_devolution_by_id(
        self, devolution_id: str, session: Any = None
    ) -> DevolutionInDb | None:
        result = (
            await self.devolutions_ds.get_devolution_by_id(
                devolution_id, session=session
            )
            if session is not None
            else await self.devolutions_ds.get_devolution_by_id(devolution_id)
        )

        if result is None:
            return None

        return DevolutionInDb.model_validate(result)

    async def get_devolution_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> DevolutionInDb | None:
        result = (
            await self.devolutions_ds.get_devolution_by_doc_number(
                doc_number, session=session
            )
            if session is not None
            else await self.devolutions_ds.get_devolution_by_doc_number(
                doc_number
            )
        )

        if result is None:
            return None

        return DevolutionInDb.model_validate(result)

    async def get_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[DevolutionInDb]:
        results = await self.devolutions_ds.get_devolutions_by_invoice(
            invoice_id, session=session
        )
        return [DevolutionInDb.model_validate(result) for result in results]

    async def get_completed_devolutions_by_invoice(
        self, invoice_id: str, session: Any = None
    ) -> list[DevolutionInDb]:
        results = (
            await self.devolutions_ds.get_completed_devolutions_by_invoice(
                invoice_id, session=session
            )
        )
        return [DevolutionInDb.model_validate(result) for result in results]

    async def update_devolution_fields(
        self,
        devolution_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> DevolutionInDb | None:
        existing = await self.get_devolution_by_id(
            devolution_id, session=session
        )
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)
        if "branchId" in fields:
            fields = {
                **fields,
                "branchId": await self.branch_resolver.resolve(
                    fields["branchId"]
                ),
            }

        result = (
            await self.devolutions_ds.update_devolution_by_id(
                devolution_id, fields, session=session
            )
            if session is not None
            else await self.devolutions_ds.update_devolution_by_id(
                devolution_id, fields
            )
        )

        if result is None:
            return None

        return DevolutionInDb.model_validate(result)

    async def update_devolution(
        self,
        devolution_id: str,
        update: UpdateDevolution,
        session: Any = None,
    ) -> DevolutionInDb:
        """Edit a pending devolution and recompute its totals.

        Only pending devolutions can be edited; once completed or cancelled the
        document is immutable. Totals are always derived from ``returnedItems``
        so the caller never sends final amounts.
        """
        existing = await self.get_devolution_by_id(
            devolution_id, session=session
        )
        if existing is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        await self.branch_resolver.assert_document_branch(existing.branchId)

        if existing.status != "pending":
            raise BusinessRuleException(
                "DEVOLUTION_NOT_PENDING",
                (
                    "Solo las devoluciones pendientes pueden editarse "
                    f"(estado actual: {existing.status})."
                ),
            )

        returned_items = (
            update.returnedItems
            if update.returnedItems is not None
            else existing.returnedItems
        )
        settings = await self.app_settings_repo.get_or_create_settings()
        items = InvoiceTotalsPolicy.normalize_sale_items(
            returned_items, settings.taxRate
        )

        fields: dict[str, Any] = {
            "returnedItems": [item.model_dump() for item in items],
            "totalCost": sum(item.cost * item.quantity for item in items),
            "total": sum(item.total for item in items),
            "updatedAt": TimeTools.get_now_in_milliseconds(),
        }
        if update.description is not None:
            fields["description"] = update.description

        updated = await self.update_devolution_fields(
            devolution_id, fields, session=session
        )
        if updated is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        return updated

    async def delete_devolution_by_id(
        self, devolution_id: str
    ) -> DevolutionInDb | None:
        existing = await self.get_devolution_by_id(devolution_id)
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)

        result = await self.devolutions_ds.delete_devolution_by_id(
            devolution_id
        )

        if result is None:
            return None

        return DevolutionInDb.model_validate(result)
