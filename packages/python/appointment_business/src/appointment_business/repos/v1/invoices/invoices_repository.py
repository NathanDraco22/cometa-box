from typing import Any

from onion_auth import CounterManager

from appointment_business.core.branches import BranchResolver
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.invoices import (
    InvoicePolicy,
    InvoiceTotalsPolicy,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.clients import ClientsRepository
from appointment_business.repos.v1.common.models import (
    ClientInfo,
    MixedPaymentPart,
    UserInfo,
)
from appointment_business.repos.v1.counters import CountersRepository
from appointment_business.repos.v1.users.models.user_model import UserInDb
from appointment_business.tools import SearchTools, TimeTools, UuidTool

from .data.invoices_datasource import InvoicesDataSource
from .models.invoice_model import (
    CreateInvoice,
    InvoiceInDb,
    UpdateInvoice,
)
from .models.invoice_totals_model import (
    InvoicePaymentTypeTotal,
    InvoiceTotals,
    ProductSalesSummary,
    ProductSalesTotal,
)


class InvoicesRepository:
    _instance: "InvoicesRepository|None" = None

    def __init__(
        self,
        invoices_ds: InvoicesDataSource,
        clients_repo: ClientsRepository | None = None,
        counters_repo: CountersRepository | None = None,
        app_settings_repo: AppSettingsRepository | None = None,
        branch_resolver: BranchResolver | None = None,
    ):
        self.invoices_ds = invoices_ds
        self.clients_repo = (
            clients_repo
            if clients_repo is not None
            else ClientsRepository.get_instance()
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
    def get_instance(cls) -> "InvoicesRepository":
        if cls._instance is None:
            cls._instance = cls(InvoicesDataSource())
        return cls._instance

    @staticmethod
    def _build_search_prefixes(invoice: Any) -> list[str]:
        if isinstance(invoice, InvoiceInDb):
            doc_number = invoice.docNumber
            client_info: Any = invoice.clientInfo
        else:
            doc_number = invoice.get("docNumber")
            client_info = invoice.get("clientInfo") or {}

        if isinstance(client_info, ClientInfo):
            full_name = client_info.fullName
            phone = client_info.phone
        else:
            full_name = client_info.get("fullName")
            phone = client_info.get("phone")

        return SearchTools.generate_prefixes(
            doc_number,
            full_name,
            phone,
        )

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
    def _sanitize_mixed_payments(
        parts: list[MixedPaymentPart] | None,
    ) -> list[MixedPaymentPart]:
        """Descarta cualquier snapshot que intente imponer el cliente.

        El snapshot de cada tramo solo lo construye el servidor durante el
        pipeline de completado.
        """

        if not parts:
            return []

        return [
            part.model_copy(update={"bankAccountSnapshot": None})
            for part in parts
        ]

    @staticmethod
    def _policy_from_document(invoice: InvoiceInDb) -> InvoicePolicy:
        return InvoicePolicy(
            status=invoice.status,
            financial_status=invoice.financialStatus,
            total=invoice.total,
            amount_paid=invoice.amountPaid,
            sale_items_count=len(invoice.saleItems),
        )

    async def create_invoice(
        self,
        create: CreateInvoice,
        created_by: UserInDb,
        session: Any = None,
    ) -> InvoiceInDb:
        requested_branch = (
            create.branchId if "branchId" in create.model_fields_set else None
        )
        branch_id = await self.branch_resolver.resolve(requested_branch)

        client = await self.clients_repo.get_client_by_id(create.clientId)
        if client is None:
            raise BusinessRuleException(
                "CLIENT_NOT_FOUND",
                f"No existe el cliente {create.clientId}.",
            )

        settings = await self.app_settings_repo.get_or_create_settings()
        items = InvoiceTotalsPolicy.normalize_sale_items(
            create.saleItems, settings.taxRate
        )
        breakdown = InvoiceTotalsPolicy.calculate_invoice_totals(
            items, create.discountType, create.discountValue
        )

        doc_number = await CounterManager(self.counters_repo).next_number(
            "invoice", prefix="FAC-", width=6, session=session
        )

        data = create.model_dump(
            exclude={
                "status",
                "financialStatus",
                "saleItems",
                "itemDiscounts",
                "invoiceDiscount",
                "subTotal",
                "totalIva",
                "totalCost",
                "total",
                "amountPaid",
                "paidAt",
                "completedAt",
                "cancelledAt",
                "cancellationReason",
            }
        )
        data["clientId"] = client.id
        data["branchId"] = branch_id
        data["docNumber"] = doc_number
        data["clientInfo"] = self._client_info(client)
        data["mixedPayments"] = [
            part.model_dump()
            for part in self._sanitize_mixed_payments(create.mixedPayments)
        ]
        data["saleItems"] = items
        data["subTotal"] = breakdown.sub_total
        data["itemDiscounts"] = breakdown.item_discounts
        data["invoiceDiscount"] = breakdown.invoice_discount
        data["totalIva"] = breakdown.total_iva
        data["totalCost"] = breakdown.total_cost
        data["total"] = breakdown.total

        new_invoice = InvoiceInDb(
            id=UuidTool.generate_uuid(),
            createdBy=self._user_info(created_by),
            status="draft",
            financialStatus="pending",
            amountPaid=0,
            searchPrefixes=self._build_search_prefixes(data),
            createdAt=TimeTools.get_now_in_milliseconds(),
            updatedAt=None,
            **data,
        )

        if session is None:
            await self.invoices_ds.create_invoice(new_invoice.model_dump())
        else:
            await self.invoices_ds.create_invoice(
                new_invoice.model_dump(), session=session
            )

        return new_invoice

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> InvoiceInDb | None:
        result = (
            await self.invoices_ds.get_invoice_by_id(invoice_id, session=session)
            if session is not None
            else await self.invoices_ds.get_invoice_by_id(invoice_id)
        )

        if result is None:
            return None

        return InvoiceInDb.model_validate(result)

    async def get_invoice_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> InvoiceInDb | None:
        result = (
            await self.invoices_ds.get_invoice_by_doc_number(
                doc_number, session=session
            )
            if session is not None
            else await self.invoices_ds.get_invoice_by_doc_number(doc_number)
        )

        if result is None:
            return None

        return InvoiceInDb.model_validate(result)

    async def get_invoices(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.invoices_ds.get_invoices(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )
        return [InvoiceInDb.model_validate(result) for result in results]

    async def get_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        results = await self.invoices_ds.get_invoices_by_client(
            client_id, limit=limit, offset=offset
        )
        return [InvoiceInDb.model_validate(result) for result in results]

    async def get_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.invoices_ds.get_pending_invoices_by_client(
            client_id, branch_id=branch_id, limit=limit, offset=offset
        )
        return [InvoiceInDb.model_validate(result) for result in results]

    async def get_totals(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> InvoiceTotals:
        await self._validate_branch_query(branch_id)
        result = await self.invoices_ds.get_totals(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )
        if isinstance(result, InvoiceTotals):
            return result
        return InvoiceTotals.model_validate(result)

    async def get_totals_by_payment_type(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> list[InvoicePaymentTypeTotal]:
        await self._validate_branch_query(branch_id)
        results = await self.invoices_ds.get_totals_by_payment_type(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )
        return [
            result
            if isinstance(result, InvoicePaymentTypeTotal)
            else InvoicePaymentTypeTotal.model_validate(result)
            for result in results
        ]

    async def get_product_sales(
        self, limit: int = 50, branch_id: str | None = None
    ) -> list[ProductSalesSummary]:
        await self._validate_branch_query(branch_id)
        results = await self.invoices_ds.get_product_sales(
            limit=limit, branch_id=branch_id
        )
        return [
            result
            if isinstance(result, ProductSalesSummary)
            else ProductSalesSummary.model_validate(result)
            for result in results
        ]

    async def get_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[InvoiceInDb]:
        await self._validate_branch_query(branch_id)
        results = await self.invoices_ds.get_invoices_by_product(
            product_id, branch_id=branch_id, limit=limit, offset=offset
        )
        return [InvoiceInDb.model_validate(result) for result in results]

    async def get_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ) -> ProductSalesTotal:
        await self._validate_branch_query(branch_id)
        result = await self.invoices_ds.get_product_sales_total(
            product_id, branch_id=branch_id
        )
        if isinstance(result, ProductSalesTotal):
            return result
        return ProductSalesTotal.model_validate(result)

    async def update_invoice_by_id(
        self, invoice_id: str, update: UpdateInvoice
    ) -> InvoiceInDb | None:
        existing = await self.get_invoice_by_id(invoice_id)
        if existing is None:
            return None

        await self.branch_resolver.assert_document_branch(existing.branchId)

        policy = self._policy_from_document(existing)
        decision = policy.can_edit()
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "INVOICE_NOT_DRAFT",
                decision.reason,
            )

        data = update.model_dump(exclude_unset=True)

        if "mixedPayments" in data:
            data["mixedPayments"] = [
                part.model_dump()
                for part in self._sanitize_mixed_payments(
                    update.mixedPayments
                )
            ]

        # El snapshot persistido solo lo escribe el pipeline de completado.
        # Si cambia el pago, se invalida para forzar su re-resolución.
        if {"paymentType", "mixedPayments", "bankAccountId"} & data.keys():
            data["bankAccountSnapshot"] = None

        if "clientId" in data and data["clientId"] != existing.clientId:
            client = await self.clients_repo.get_client_by_id(data["clientId"])
            if client is None:
                raise BusinessRuleException(
                    "CLIENT_NOT_FOUND",
                    f"No existe el cliente {data['clientId']}.",
                )
            data["clientInfo"] = self._client_info(client).model_dump()

        sale_items = (
            update.saleItems
            if update.saleItems is not None
            else existing.saleItems
        )
        discount_type = (
            update.discountType
            if "discountType" in data
            else existing.discountType
        )
        discount_value = (
            update.discountValue
            if "discountValue" in data
            else existing.discountValue
        )

        settings = await self.app_settings_repo.get_or_create_settings()
        normalized = InvoiceTotalsPolicy.normalize_sale_items(
            sale_items, settings.taxRate
        )
        breakdown = InvoiceTotalsPolicy.calculate_invoice_totals(
            normalized,
            discount_type,
            discount_value if discount_value is not None else 0,
        )

        data["saleItems"] = [
            item.model_dump() for item in normalized
        ]
        data["subTotal"] = breakdown.sub_total
        data["itemDiscounts"] = breakdown.item_discounts
        data["invoiceDiscount"] = breakdown.invoice_discount
        data["totalIva"] = breakdown.total_iva
        data["totalCost"] = breakdown.total_cost
        data["total"] = breakdown.total

        merged = {**existing.model_dump(), **data}
        data["searchPrefixes"] = self._build_search_prefixes(merged)
        data["updatedAt"] = TimeTools.get_now_in_milliseconds()

        result = await self.invoices_ds.update_invoice_by_id(
            invoice_id, data
        )

        if result is None:
            return None

        return InvoiceInDb.model_validate(result)

    async def update_invoice_fields(
        self,
        invoice_id: str,
        fields: dict[str, Any],
        session: Any = None,
    ) -> InvoiceInDb | None:
        existing = await self.get_invoice_by_id(invoice_id, session=session)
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
            await self.invoices_ds.update_invoice_by_id(
                invoice_id, fields, session=session
            )
            if session is not None
            else await self.invoices_ds.update_invoice_by_id(
                invoice_id, fields
            )
        )

        if result is None:
            return None

        return InvoiceInDb.model_validate(result)
