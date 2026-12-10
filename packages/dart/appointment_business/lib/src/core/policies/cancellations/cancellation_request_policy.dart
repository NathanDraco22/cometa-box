import '../common/policy_decision.dart';

/// Reglas puras para solicitudes de anulación de facturas y recibos.
///
/// Espeja `core/policies/cancellations/cancellation_request_policy.py`.
final class CancellationRequestPolicy {
  const CancellationRequestPolicy._();

  static PolicyDecision canCreateInvoiceRequest({
    required bool enabled,
    required String invoiceStatus,
    required bool hasPendingRequest,
    required bool hasActiveReceipts,
  }) {
    if (!enabled) {
      return const PolicyDecision.deny(
        code: 'INVOICE_CANCELLATIONS_DISABLED',
        reason:
            'Las solicitudes de anulación de facturas están desactivadas en AppSettings.',
      );
    }

    if (invoiceStatus != 'completed') {
      return const PolicyDecision.deny(
        code: 'INVOICE_NOT_COMPLETED',
        reason: 'Solo se pueden anular mediante solicitud facturas completadas.',
      );
    }

    if (hasPendingRequest) {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_REQUEST_ALREADY_PENDING',
        reason:
            'Ya existe una solicitud de anulación pendiente para este documento.',
      );
    }

    if (hasActiveReceipts) {
      return const PolicyDecision.deny(
        code: 'INVOICE_HAS_ACTIVE_RECEIPTS',
        reason:
            'La factura tiene recibos de abono activos; anula los recibos antes de anular la factura.',
      );
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision canCreateReceiptRequest({
    required bool enabled,
    required bool isDeleted,
    required bool isMixedPayment,
    required bool hasPendingRequest,
  }) {
    if (!enabled) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_CANCELLATIONS_DISABLED',
        reason:
            'Las solicitudes de anulación de recibos están desactivadas en AppSettings.',
      );
    }

    if (isDeleted) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_ALREADY_CANCELLED',
        reason: 'El recibo ya se encuentra cancelado.',
      );
    }

    if (isMixedPayment) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY',
        reason:
            'Un recibo de pago combinado solo se cancela al cancelar su factura origen.',
      );
    }

    if (hasPendingRequest) {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_REQUEST_ALREADY_PENDING',
        reason:
            'Ya existe una solicitud de anulación pendiente para este documento.',
      );
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision canReview({
    required String currentStatus,
    required String reviewerRole,
  }) {
    if (currentStatus != 'pending') {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_REQUEST_NOT_PENDING',
        reason: 'La solicitud de anulación ya fue resuelta o cancelada.',
      );
    }

    if (reviewerRole != 'admin') {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_REVIEW_FORBIDDEN',
        reason:
            'Solo un administrador puede aprobar o rechazar solicitudes de anulación.',
      );
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision canCancelOwnRequest({
    required String currentStatus,
    required String requesterId,
    required String actorId,
    required String actorRole,
  }) {
    if (currentStatus != 'pending') {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_REQUEST_NOT_PENDING',
        reason: 'La solicitud de anulación ya fue resuelta o cancelada.',
      );
    }

    if (actorId != requesterId && actorRole != 'admin') {
      return const PolicyDecision.deny(
        code: 'CANCELLATION_CANCEL_FORBIDDEN',
        reason:
            'Solo quien creó la solicitud o un administrador puede cancelarla.',
      );
    }

    return const PolicyDecision.allow();
  }
}
