from __future__ import annotations

from appointment_business.core.policies.common import PolicyDecision


class CancellationRequestPolicy:
    """Reglas puras para solicitudes de anulación de facturas y recibos."""

    @staticmethod
    def can_create_invoice_request(
        *,
        enabled: bool,
        invoice_status: str,
        has_pending_request: bool,
        has_active_receipts: bool,
    ) -> PolicyDecision:
        if not enabled:
            return PolicyDecision.deny(
                code="INVOICE_CANCELLATIONS_DISABLED",
                reason=(
                    "Las solicitudes de anulación de facturas están "
                    "desactivadas en AppSettings."
                ),
            )

        if invoice_status != "completed":
            return PolicyDecision.deny(
                code="INVOICE_NOT_COMPLETED",
                reason="Solo se pueden anular facturas completadas.",
            )

        if has_pending_request:
            return PolicyDecision.deny(
                code="CANCELLATION_REQUEST_ALREADY_PENDING",
                reason=(
                    "Ya existe una solicitud de anulación pendiente para esta "
                    "factura."
                ),
            )

        if has_active_receipts:
            return PolicyDecision.deny(
                code="INVOICE_HAS_ACTIVE_RECEIPTS",
                reason=(
                    "La factura tiene recibos de abono activos; anula los "
                    "recibos antes de anular la factura."
                ),
            )

        return PolicyDecision.allow()

    @staticmethod
    def can_create_receipt_request(
        *,
        enabled: bool,
        is_deleted: bool,
        is_mixed_payment: bool,
        has_pending_request: bool,
    ) -> PolicyDecision:
        if not enabled:
            return PolicyDecision.deny(
                code="RECEIPT_CANCELLATIONS_DISABLED",
                reason=(
                    "Las solicitudes de anulación de recibos están "
                    "desactivadas en AppSettings."
                ),
            )

        if is_deleted:
            return PolicyDecision.deny(
                code="RECEIPT_ALREADY_CANCELLED",
                reason="El recibo ya está cancelado.",
            )

        if is_mixed_payment:
            return PolicyDecision.deny(
                code="RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY",
                reason=(
                    "Un recibo de pago combinado solo se cancela al cancelar "
                    "su factura origen."
                ),
            )

        if has_pending_request:
            return PolicyDecision.deny(
                code="CANCELLATION_REQUEST_ALREADY_PENDING",
                reason=(
                    "Ya existe una solicitud de anulación pendiente para este "
                    "recibo."
                ),
            )

        return PolicyDecision.allow()

    @staticmethod
    def can_review(
        *,
        current_status: str,
        reviewer_role: str,
    ) -> PolicyDecision:
        if current_status != "pending":
            return PolicyDecision.deny(
                code="CANCELLATION_REQUEST_NOT_PENDING",
                reason="La solicitud de anulación ya fue resuelta o cancelada.",
            )

        if reviewer_role != "admin":
            return PolicyDecision.deny(
                code="CANCELLATION_REVIEW_FORBIDDEN",
                reason=(
                    "Solo un administrador puede aprobar o rechazar "
                    "solicitudes de anulación."
                ),
            )

        return PolicyDecision.allow()

    @staticmethod
    def can_cancel_own_request(
        *,
        current_status: str,
        requester_id: str,
        actor_id: str,
        actor_role: str,
    ) -> PolicyDecision:
        if current_status != "pending":
            return PolicyDecision.deny(
                code="CANCELLATION_REQUEST_NOT_PENDING",
                reason="La solicitud de anulación ya fue resuelta o cancelada.",
            )

        if actor_id != requester_id and actor_role != "admin":
            return PolicyDecision.deny(
                code="CANCELLATION_CANCEL_FORBIDDEN",
                reason=(
                    "Solo quien creó la solicitud o un administrador puede "
                    "cancelarla."
                ),
            )

        return PolicyDecision.allow()


__all__ = ["CancellationRequestPolicy"]
