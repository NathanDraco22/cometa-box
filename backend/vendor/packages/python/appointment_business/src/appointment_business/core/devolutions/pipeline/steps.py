from appointment_business.core.default_values import ORIGIN_BRANCH_ID
from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.branches import BranchPolicy
from appointment_business.core.policies.devolutions import DevolutionPolicy
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.product_movements import (
    CreateProductMovement,
    ProductMovementsRepository,
)
from appointment_business.repos.v1.products import QuantityAttempt
from appointment_business.tools import TimeTools

from .base import PipelineStep
from .context import CancelDevolutionContext, CompleteDevolutionContext


class LoadDevolutionForCompleteStep(
    PipelineStep[CompleteDevolutionContext]
):
    def __init__(self, devolutions_repo) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = await self.devolutions_repo.get_devolution_by_id(
            context.devolution_id, session=context.session
        )
        if devolution is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        # A devolution created directly as completed has not yet touched stock
        # or stamped ``completedAt``; it is the only completed state allowed to
        # run this pipeline. Any later call on a completed devolution is denied.
        is_new_completed = (
            devolution.status == "completed"
            and devolution.completedAt is None
        )
        if not is_new_completed:
            decision = DevolutionPolicy.can_complete(devolution.status)
            if not decision.allowed:
                raise BusinessRuleException(
                    decision.code or "DEVOLUTION_NOT_PENDING",
                    decision.reason,
                )

        context.devolution = devolution


class ValidateBillingEnabledStep(PipelineStep[CompleteDevolutionContext]):
    def __init__(self, app_settings_repo) -> None:
        self.app_settings_repo = app_settings_repo

    async def execute(self, context: CompleteDevolutionContext) -> None:
        settings = await self.app_settings_repo.get_or_create_settings()
        if not settings.enableBillingModule:
            raise BusinessRuleException(
                "BILLING_MODULE_DISABLED",
                "El módulo de facturación está deshabilitado.",
            )


class LoadOriginalInvoiceAndPriorDevolutionsStep(
    PipelineStep[CompleteDevolutionContext]
):
    def __init__(self, invoices_repo, devolutions_repo) -> None:
        self.invoices_repo = invoices_repo
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la devolución para completarla.",
            )

        invoice = await self.invoices_repo.get_invoice_by_id(
            devolution.originalInvoiceId, session=context.session
        )
        if invoice is None:
            raise NotFoundException("INVOICE_NOT_FOUND")

        branch_decision = BranchPolicy.validate_branch_match(
            document_branch_id=devolution.branchId,
            related_branch_id=invoice.branchId,
        )
        if not branch_decision.allowed:
            raise BusinessRuleException(
                branch_decision.code or "BRANCH_MISMATCH",
                branch_decision.reason,
            )

        completed = (
            await self.devolutions_repo.get_completed_devolutions_by_invoice(
                invoice.id, session=context.session
            )
        )

        previously_returned: dict[str, int] = {}
        for prior in completed:
            if prior.id == devolution.id:
                continue
            for item in prior.returnedItems:
                product_id = item.product.id
                previously_returned[product_id] = (
                    previously_returned.get(product_id, 0) + item.quantity
                )

        context.invoice = invoice
        context.previously_returned_by_product = previously_returned


class ValidateDevolutionItemsStep(
    PipelineStep[CompleteDevolutionContext]
):
    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = context.devolution
        invoice = context.invoice
        if devolution is None or invoice is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Faltan la devolución o la factura para validar los ítems.",
            )

        decision = DevolutionPolicy.validate_devolution_items(
            invoice,
            devolution.returnedItems,
            context.previously_returned_by_product,
        )
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "DEVOLUTION_QTY_EXCEEDS_SOLD",
                decision.reason,
            )


class RestoreReturnedStockStep(PipelineStep[CompleteDevolutionContext]):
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

    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la devolución para restaurar inventario.",
            )

        item_entries = [
            item
            for item in devolution.returnedItems
            if DevolutionPolicy.should_restore_stock(item) and item.quantity > 0
        ]
        if not item_entries:
            return

        now = TimeTools.get_now_in_milliseconds()
        branch_id = (
            getattr(devolution, "branchId", ORIGIN_BRANCH_ID)
            or ORIGIN_BRANCH_ID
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

        movements = [
            CreateProductMovement(
                branchId=branch_id,
                documentId=devolution.docNumber,
                productId=item.product.id,
                productName=item.product.name,
                type="in",
                subType="devolution",
                quantity=item.quantity,
            )
            for item in item_entries
        ]
        await self.product_movements_repo.create_movements_batch(
            movements,
            session=context.session,
            created_at=now,
        )


class MarkDevolutionCompletedStep(
    PipelineStep[CompleteDevolutionContext]
):
    def __init__(self, devolutions_repo) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la devolución para completarla.",
            )

        completed_by = context.completed_by
        now_ms = TimeTools.get_now_in_milliseconds()
        completed_by_info = UserInfo(
            id=completed_by.id,
            username=completed_by.username,
            fullName=completed_by.fullName,
        ).model_dump()

        updated = await self.devolutions_repo.update_devolution_fields(
            devolution.id,
            {
                "status": "completed",
                "completedAt": now_ms,
                "completedBy": completed_by_info,
                "updatedAt": now_ms,
            },
            session=context.session,
        )
        if updated is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        context.devolution = updated


class BuildCompleteDevolutionResultStep(
    PipelineStep[CompleteDevolutionContext]
):
    def __init__(self, devolutions_repo=None) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CompleteDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None and self.devolutions_repo is not None:
            devolution = await self.devolutions_repo.get_devolution_by_id(
                context.devolution_id, session=context.session
            )

        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_RESULT_MISSING",
                "La devolución completada no está disponible.",
            )

        context.devolution = devolution
        context.result = devolution


class LoadDevolutionForCancelStep(PipelineStep[CancelDevolutionContext]):
    def __init__(self, devolutions_repo) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CancelDevolutionContext) -> None:
        devolution = await self.devolutions_repo.get_devolution_by_id(
            context.devolution_id, session=context.session
        )
        if devolution is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        decision = DevolutionPolicy.can_cancel(devolution.status)
        if not decision.allowed:
            raise BusinessRuleException(
                decision.code or "DEVOLUTION_ALREADY_CANCELLED",
                decision.reason,
            )

        context.devolution = devolution


class RevertRestoredStockStep(PipelineStep[CancelDevolutionContext]):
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

    def should_execute(self, context: CancelDevolutionContext) -> bool:
        return (
            context.devolution is not None
            and context.devolution.status == "completed"
        )

    async def execute(self, context: CancelDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la devolución para revertir inventario.",
            )

        item_entries = [
            item
            for item in devolution.returnedItems
            if DevolutionPolicy.should_restore_stock(item) and item.quantity > 0
        ]
        if not item_entries:
            return

        now = TimeTools.get_now_in_milliseconds()
        branch_id = (
            getattr(devolution, "branchId", ORIGIN_BRANCH_ID)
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

        movements = [
            CreateProductMovement(
                branchId=branch_id,
                documentId=devolution.docNumber,
                productId=item.product.id,
                productName=item.product.name,
                type="out",
                subType="devolution_cancellation",
                quantity=item.quantity,
            )
            for item in item_entries
        ]
        await self.product_movements_repo.create_movements_batch(
            movements,
            session=context.session,
            created_at=now,
        )


class MarkDevolutionCancelledStep(PipelineStep[CancelDevolutionContext]):
    def __init__(self, devolutions_repo) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CancelDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la devolución para cancelarla.",
            )

        cancelled_by = context.cancelled_by
        now_ms = TimeTools.get_now_in_milliseconds()
        cancelled_by_info = UserInfo(
            id=cancelled_by.id,
            username=cancelled_by.username,
            fullName=cancelled_by.fullName,
        ).model_dump()

        updated = await self.devolutions_repo.update_devolution_fields(
            devolution.id,
            {
                "status": "cancelled",
                "cancelledAt": now_ms,
                "cancelledBy": cancelled_by_info,
                "cancellationReason": context.reason,
                "updatedAt": now_ms,
            },
            session=context.session,
        )
        if updated is None:
            raise NotFoundException("DEVOLUTION_NOT_FOUND")

        context.devolution = updated
        context.result = updated


class BuildCancelDevolutionResultStep(
    PipelineStep[CancelDevolutionContext]
):
    def __init__(self, devolutions_repo=None) -> None:
        self.devolutions_repo = devolutions_repo

    async def execute(self, context: CancelDevolutionContext) -> None:
        devolution = context.devolution
        if devolution is None and self.devolutions_repo is not None:
            devolution = await self.devolutions_repo.get_devolution_by_id(
                context.devolution_id, session=context.session
            )

        if devolution is None:
            raise BusinessRuleException(
                "DEVOLUTION_PIPELINE_RESULT_MISSING",
                "La devolución cancelada no está disponible.",
            )

        context.devolution = devolution
        context.result = devolution


__all__ = [
    "BuildCancelDevolutionResultStep",
    "BuildCompleteDevolutionResultStep",
    "LoadDevolutionForCancelStep",
    "LoadDevolutionForCompleteStep",
    "LoadOriginalInvoiceAndPriorDevolutionsStep",
    "MarkDevolutionCancelledStep",
    "MarkDevolutionCompletedStep",
    "RestoreReturnedStockStep",
    "RevertRestoredStockStep",
    "ValidateBillingEnabledStep",
    "ValidateDevolutionItemsStep",
]
