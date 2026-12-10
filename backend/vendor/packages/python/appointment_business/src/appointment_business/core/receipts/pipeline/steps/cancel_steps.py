from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.core.receipts.pipeline.base import PipelineStep
from appointment_business.core.receipts.pipeline.context import (
    CancelReceiptContext,
)
from appointment_business.repos.v1.cash_movements import CreateCashMovement


class LoadReceiptForCancelStep(PipelineStep[CancelReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CancelReceiptContext) -> None:
        receipt = await self.receipts_repo.get_receipt_by_id(
            context.receipt_id, session=context.session
        )
        if receipt is None:
            raise BusinessRuleException(
                "RECEIPT_NOT_FOUND",
                f"No existe el recibo {context.receipt_id}.",
            )

        self.receipts_repo.validate_receipt_cancellation(receipt)
        context.receipt = receipt


class RevertInvoicesPaymentStep(PipelineStep[CancelReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CancelReceiptContext) -> None:
        receipt = context.receipt
        if receipt is None:
            raise BusinessRuleException(
                "RECEIPT_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta el recibo para revertir sus pagos.",
            )

        await self.receipts_repo.revert_invoice_payments(
            receipt, session=context.session
        )


class MarkReceiptCancelledStep(PipelineStep[CancelReceiptContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    async def execute(self, context: CancelReceiptContext) -> None:
        context.receipt = await self.receipts_repo.mark_receipt_cancelled(
            context.receipt_id,
            context.cancelled_by,
            context.reason,
            session=context.session,
        )


class RegisterReceiptRefundCashMovementStep(
    PipelineStep[CancelReceiptContext]
):
    def __init__(self, cash_movements_repo) -> None:
        self.cash_movements_repo = cash_movements_repo

    def should_execute(self, context: CancelReceiptContext) -> bool:
        return (
            context.receipt is not None
            and context.receipt.paymentMethod == "cash"
        )

    async def execute(self, context: CancelReceiptContext) -> None:
        receipt = context.receipt
        if receipt is None:
            raise BusinessRuleException(
                "RECEIPT_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta el recibo para registrar la salida de caja.",
            )

        context.refund_cash_movement = (
            await self.cash_movements_repo.create_cash_movement(
                CreateCashMovement(
                    branchId=receipt.branchId,
                    type="out",
                    amount=receipt.total,
                    reason=f"Anulación de recibo {receipt.docNumber}",
                ),
                context.cancelled_by,
                session=context.session,
            )
        )


class BuildCancelReceiptResultStep(PipelineStep[CancelReceiptContext]):
    async def execute(self, context: CancelReceiptContext) -> None:
        if context.receipt is None:
            raise BusinessRuleException(
                "RECEIPT_PIPELINE_RESULT_MISSING",
                "El recibo cancelado no está disponible.",
            )

        context.result = context.receipt


__all__ = [
    "BuildCancelReceiptResultStep",
    "LoadReceiptForCancelStep",
    "MarkReceiptCancelledStep",
    "RegisterReceiptRefundCashMovementStep",
    "RevertInvoicesPaymentStep",
]
