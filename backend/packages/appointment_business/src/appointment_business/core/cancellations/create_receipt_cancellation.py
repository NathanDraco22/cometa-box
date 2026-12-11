from appointment_business.core.exceptions import (
    BusinessRuleException,
    NotFoundException,
)
from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.common.models import UserInfo
from appointment_business.repos.v1.receipt_cancellation_requests import (
    BaseReceiptCancellationRequest,
    CreateReceiptCancellationRequest,
    ReceiptCancellationRequestInDb,
    ReceiptCancellationRequestsRepository,
)
from appointment_business.repos.v1.receipts import ReceiptsRepository
from appointment_business.repos.v1.users import UserInDb


async def create_receipt_cancellation_request(
    create: CreateReceiptCancellationRequest,
    current_user: UserInDb,
    *,
    receipts_repo: ReceiptsRepository | None = None,
    requests_repo: ReceiptCancellationRequestsRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
) -> ReceiptCancellationRequestInDb:
    """Create a pending cancellation request for a non-mixed, active receipt."""
    receipts_repo = receipts_repo or ReceiptsRepository.get_instance()
    requests_repo = (
        requests_repo or ReceiptCancellationRequestsRepository.get_instance()
    )
    app_settings_repo = (
        app_settings_repo or AppSettingsRepository.get_instance()
    )

    receipt = await receipts_repo.get_receipt_by_id(create.receiptId)
    if receipt is None:
        raise NotFoundException(
            "RECEIPT_NOT_FOUND",
            f"No existe el recibo {create.receiptId}.",
        )

    settings = await app_settings_repo.get_or_create_settings()
    has_pending = await requests_repo.has_pending_for_receipt(receipt.id)

    decision = CancellationRequestPolicy.can_create_receipt_request(
        enabled=settings.useReceiptCancellations,
        is_deleted=receipt.isDeleted or receipt.cancelledAt is not None,
        is_mixed_payment=receipt.isMixedPayment,
        has_pending_request=has_pending,
    )
    if not decision.allowed:
        raise BusinessRuleException(
            decision.code or "RECEIPT_CANCELLATION_INVALID",
            decision.reason,
        )

    requested_by = create.requestedBy or UserInfo(
        id=current_user.id,
        username=current_user.username,
        fullName=current_user.fullName,
    )

    base_request = BaseReceiptCancellationRequest(
        branchId=receipt.branchId,
        receiptId=receipt.id,
        receiptDocNumber=receipt.docNumber,
        receiptTotal=receipt.total,
        receiptPaymentMethod=receipt.paymentMethod,
        clientId=receipt.clientId,
        clientInfo=receipt.clientInfo,
        reason=create.reason,
        requestedBy=requested_by,
    )
    return await requests_repo.create_receipt_cancellation_request(base_request)


__all__ = ["create_receipt_cancellation_request"]
