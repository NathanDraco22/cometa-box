from appointment_business.core.exceptions import BusinessRuleException
from appointment_business.repos.v1.cash_movements import CreateCashMovement
from appointment_business.repos.v1.receipts import (
    AppliedInvoice,
    CreateReceipt,
)

from ..base import PipelineStep
from ..context import CancelInvoiceContext, CompleteInvoiceContext


class CreateMixedReceiptsStep(PipelineStep[CompleteInvoiceContext]):
    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

    def should_execute(self, context: CompleteInvoiceContext) -> bool:
        return (
            context.invoice is not None
            and context.invoice.paymentType == "mixed"
        )

    async def execute(self, context: CompleteInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la factura para crear los recibos combinados.",
            )

        for part in invoice.mixedPayments:
            applied = part.amount
            if applied <= 0:
                continue

            create_receipt = CreateReceipt(
                branchId=invoice.branchId,
                clientId=invoice.clientId,
                clientInfo=invoice.clientInfo,
                appliedInvoices=[
                    AppliedInvoice(
                        invoiceId=invoice.id,
                        docNumber=invoice.docNumber,
                        amountApplied=applied,
                    )
                ],
                paymentMethod=part.method,
                bankReference=part.bankReference,
                bankAccountId=part.bankAccountId,
                paymentDetail=part.paymentDetail,
                total=applied,
                isMixedPayment=True,
            )
            receipt = await self.receipts_repo.create_receipt(
                create_receipt,
                context.completed_by,
                session=context.session,
                apply_payments=False,
                bank_account_snapshot=part.bankAccountSnapshot,
            )
            context.mixed_receipts.append(receipt)


class CancelInvoiceReceiptsStep(PipelineStep[CancelInvoiceContext]):
    """Cancela los recibos activos de la factura y calcula el efectivo a
    devolver.

    Los recibos mixtos no revierten saldos porque se crearon con
    ``apply_payments=False``; su importe ya quedó en ``amountPaid`` al finalizar
    la factura. Los demás recibos sí revierten su aplicación.
    """

    def __init__(self, receipts_repo) -> None:
        self.receipts_repo = receipts_repo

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
                "Falta la factura para cancelar sus recibos.",
            )

        receipts = await self.receipts_repo.get_receipts_by_invoice(
            invoice.id, session=context.session
        )
        cash_refund = 0

        for receipt in receipts:
            if receipt.isDeleted or receipt.cancelledAt is not None:
                continue

            if not receipt.isMixedPayment:
                await self.receipts_repo.revert_invoice_payments(
                    receipt, session=context.session
                )

            cancelled = await self.receipts_repo.mark_receipt_cancelled(
                receipt.id,
                context.cancelled_by,
                context.reason or "",
                session=context.session,
                cancellation_request_id=context.cancellation_request_id,
            )
            context.cancelled_receipts.append(cancelled)

            if receipt.paymentMethod == "cash":
                cash_refund += receipt.total

        if not receipts:
            if invoice.paymentType == "cash":
                cash_refund = invoice.amountPaid
            elif invoice.paymentType == "mixed":
                cash_refund = sum(
                    part.amount
                    for part in invoice.mixedPayments
                    if part.method == "cash"
                )

        context.refund_cash_amount = cash_refund


class RegisterInvoiceRefundCashMovementStep(
    PipelineStep[CancelInvoiceContext]
):
    def __init__(self, cash_movements_repo) -> None:
        self.cash_movements_repo = cash_movements_repo

    def should_execute(self, context: CancelInvoiceContext) -> bool:
        return context.refund_cash_amount > 0

    async def execute(self, context: CancelInvoiceContext) -> None:
        invoice = context.invoice
        if invoice is None:
            raise BusinessRuleException(
                "INVOICE_PIPELINE_CONTEXT_INCOMPLETE",
                "Falta la factura para registrar la salida de caja.",
            )

        context.refund_cash_movement = (
            await self.cash_movements_repo.create_cash_movement(
                CreateCashMovement(
                    branchId=invoice.branchId,
                    type="out",
                    amount=context.refund_cash_amount,
                    reason=f"Anulación de factura {invoice.docNumber}",
                ),
                context.cancelled_by,
                session=context.session,
            )
        )


__all__ = [
    "CancelInvoiceReceiptsStep",
    "CreateMixedReceiptsStep",
    "RegisterInvoiceRefundCashMovementStep",
]
