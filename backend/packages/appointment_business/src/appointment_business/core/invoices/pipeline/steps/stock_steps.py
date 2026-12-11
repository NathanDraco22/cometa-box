from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.policies.invoices import InvoicePolicy
from appointment_business.core.policies.products import ProductPolicy
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementsRepository,
)
from appointment_business.repos.v1.products import QuantityAttempt
from appointment_business.tools import TimeTools

from ..base import PipelineStep
from ..context import CancelInvoiceContext, CompleteInvoiceContext


class DeductStockStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(
        self,
        products_repo,
        product_movements_repo: ProductMovementsRepository | None = None,
    ) -> None:
        self.products_repo = products_repo
        self.product_movements_repo = (
            product_movements_repo
            if product_movements_repo is not None
            else ProductMovementsRepository.get_instance()
        )

    async def execute(self, context: CompleteInvoiceContext) -> None:
        settings = context.settings
        if settings is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la configuración para descontar inventario.",
            )

        item_entries = [
            item
            for item in context.normalized_items
            if InvoicePolicy.should_affect_stock(item)
        ]
        if not item_entries:
            return

        if not settings.enableProductsModule:
            decision = ProductPolicy.validate_products_module(False)
            raise BusinessRuleException(
                decision.code or "PRODUCTS_MODULE_DISABLED",
                decision.reason,
            )

        now = TimeTools.get_now_in_milliseconds()
        branch_id = (
            getattr(context.invoice, "branchId", ORIGIN_BRANCH_ID)
            or ORIGIN_BRANCH_ID
        )
        attempts = [
            QuantityAttempt(productId=item.product.id, delta=-item.quantity)
            for item in item_entries
        ]
        await self.products_repo.apply_quantity_attempts(
            attempts,
            branch_id,
            updated_at=now,
            session=context.session,
        )

        doc_number = (
            context.invoice.docNumber if context.invoice is not None else None
        )
        movements = [
            CreateProductMovement(
                branchId=branch_id,
                documentId=doc_number,
                productId=item.product.id,
                productName=item.product.name,
                type="out",
                subType="invoice",
                quantity=item.quantity,
            )
            for item in item_entries
            if item.quantity > 0
        ]
        await self.product_movements_repo.create_movements_batch(
            movements,
            session=context.session,
            created_at=now,
        )


class RestoreStockStep(PipelineStep[CancelInvoiceContext]):
    def __init__(
        self,
        products_repo,
        product_movements_repo: ProductMovementsRepository | None = None,
    ) -> None:
        self.products_repo = products_repo
        self.product_movements_repo = (
            product_movements_repo
            if product_movements_repo is not None
            else ProductMovementsRepository.get_instance()
        )

    def should_execute(self, context: CancelInvoiceContext) -> bool:
        return (
            context.invoice is not None
            and context.invoice.status == "completed"
        )

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la factura para restaurar inventario.",
            )

        item_entries = [
            item
            for item in invoice.saleItems
            if item.product.productType == "item"
        ]
        if not item_entries:
            return

        now = TimeTools.get_now_in_milliseconds()
        branch_id = (
            getattr(invoice, "branchId", ORIGIN_BRANCH_ID) or ORIGIN_BRANCH_ID
        )
        attempts = [
            QuantityAttempt(productId=item.product.id, delta=item.quantity)
            for item in item_entries
        ]
        await self.products_repo.apply_quantity_attempts(
            attempts,
            branch_id,
            updated_at=now,
            session=context.session,
        )

        document_id = context.movement_document_id or invoice.docNumber
        movements = [
            CreateProductMovement(
                branchId=branch_id,
                documentId=document_id,
                productId=item.product.id,
                productName=item.product.name,
                type="in",
                subType="invoice_cancellation",
                quantity=item.quantity,
            )
            for item in item_entries
            if item.quantity > 0
        ]
        await self.product_movements_repo.create_movements_batch(
            movements,
            session=context.session,
            created_at=now,
        )


__all__ = ["DeductStockStep", "RestoreStockStep"]
