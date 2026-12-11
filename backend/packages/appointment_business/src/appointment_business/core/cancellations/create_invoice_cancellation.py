from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.invoice_cancellation_requests import (
    CreateInvoiceCancellationRequest,
    InvoiceCancellationRequestInDb,
    InvoiceCancellationRequestsRepository,
)
from appointment_business.repos.v1.invoices import InvoicesRepository
from appointment_business.repos.v1.receipts import ReceiptsRepository
from appointment_business.repos.v1.users import UserInDb
from appointment_business.tools import SearchTools, TimeTools, UuidTool


async def create_invoice_cancellation(
    create: CreateInvoiceCancellationRequest,
    current_user: UserInDb,
    *,
    invoices_repo: InvoicesRepository | None = None,
    receipts_repo: ReceiptsRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
    requests_repo: InvoiceCancellationRequestsRepository | None = None,
) -> InvoiceCancellationRequestInDb:
    invoices_repo = invoices_repo or InvoicesRepository.get_instance()
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    app_settings_repo = (
        app_settings_repo or AppSettingsRepository.get_instance()
    )
    requests_repo = (
        requests_repo or InvoiceCancellationRequestsRepository.get_instance()
    )

    invoice = await invoices_repo.get_invoice_by_id(create.invoiceId)
    if invoice is None:
        raise NotFoundException("INVOICE_NOT_FOUND")

    settings = await app_settings_repo.get_or_create_settings()
    has_pending = await requests_repo.has_pending_for_invoice(invoice.id)
    receipts = await receipts_repo.get_receipts_by_invoice(invoice.id)
    has_active_receipts = any(
        not receipt.isDeleted and not receipt.isMixedPayment
        for receipt in receipts
    )

    decision = CancellationRequestPolicy.can_create_invoice_request(
        enabled=settings.useInvoiceCancellations,
        invoice_status=invoice.status,
        has_pending_request=has_pending,
        has_active_receipts=has_active_receipts,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "INVOICE_CANCELLATION_FORBIDDEN",
            decision.reason,
        )

    doc_number = await requests_repo.next_doc_number()
    requested_by = create.requestedBy or UserInfo(
        id=current_user.id,
        username=current_user.username,
        fullName=current_user.fullName,
    )
    now_ms = TimeTools.get_now_in_milliseconds()
    request_doc = InvoiceCancellationRequestInDb(
        id=UuidTool.generate_uuid(),
        docNumber=doc_number,
        branchId=invoice.branchId,
        invoiceId=invoice.id,
        invoiceDocNumber=invoice.docNumber,
        invoiceTotal=invoice.total,
        invoicePaymentType=invoice.paymentType,
        invoiceStatus=invoice.status,
        clientId=invoice.clientId,
        clientInfo=invoice.clientInfo,
        reason=create.reason,
        requestedBy=requested_by,
        status="pending",
        searchPrefixes=SearchTools.generate_prefixes(
            doc_number,
            invoice.docNumber,
            invoice.clientInfo.fullName,
            invoice.clientInfo.phone,
        ),
        createdAt=now_ms,
        updatedAt=None,
        isDeleted=False,
    )
    return await requests_repo.save_request(request_doc)


__all__ = ["create_invoice_cancellation"]
