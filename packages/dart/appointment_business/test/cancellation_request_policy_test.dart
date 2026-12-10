import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('CancellationRequestPolicy.canCreateInvoiceRequest', () {
    test('permite cuando está habilitado y cumple todas las reglas', () {
      final decision = CancellationRequestPolicy.canCreateInvoiceRequest(
        enabled: true,
        invoiceStatus: InvoiceStatus.completed,
        hasPendingRequest: false,
        hasActiveReceipts: false,
      );

      expect(decision.allowed, isTrue);
      expect(decision.code, isNull);
    });

    test('deniega cuando el módulo de solicitudes de factura está apagado', () {
      final decision = CancellationRequestPolicy.canCreateInvoiceRequest(
        enabled: false,
        invoiceStatus: InvoiceStatus.completed,
        hasPendingRequest: false,
        hasActiveReceipts: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'INVOICE_CANCELLATIONS_DISABLED');
    });

    test('deniega si la factura no está completada', () {
      final decision = CancellationRequestPolicy.canCreateInvoiceRequest(
        enabled: true,
        invoiceStatus: InvoiceStatus.draft,
        hasPendingRequest: false,
        hasActiveReceipts: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'INVOICE_NOT_COMPLETED');
    });

    test('deniega si ya existe una solicitud pendiente', () {
      final decision = CancellationRequestPolicy.canCreateInvoiceRequest(
        enabled: true,
        invoiceStatus: InvoiceStatus.completed,
        hasPendingRequest: true,
        hasActiveReceipts: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_REQUEST_ALREADY_PENDING');
    });

    test('deniega si la factura tiene recibos activos', () {
      final decision = CancellationRequestPolicy.canCreateInvoiceRequest(
        enabled: true,
        invoiceStatus: InvoiceStatus.completed,
        hasPendingRequest: false,
        hasActiveReceipts: true,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'INVOICE_HAS_ACTIVE_RECEIPTS');
    });
  });

  group('CancellationRequestPolicy.canCreateReceiptRequest', () {
    test('permite cuando está habilitado y cumple todas las reglas', () {
      final decision = CancellationRequestPolicy.canCreateReceiptRequest(
        enabled: true,
        isDeleted: false,
        isMixedPayment: false,
        hasPendingRequest: false,
      );

      expect(decision.allowed, isTrue);
    });

    test('deniega cuando está deshabilitado', () {
      final decision = CancellationRequestPolicy.canCreateReceiptRequest(
        enabled: false,
        isDeleted: false,
        isMixedPayment: false,
        hasPendingRequest: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'RECEIPT_CANCELLATIONS_DISABLED');
    });

    test('deniega si el recibo ya fue cancelado/eliminado', () {
      final decision = CancellationRequestPolicy.canCreateReceiptRequest(
        enabled: true,
        isDeleted: true,
        isMixedPayment: false,
        hasPendingRequest: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'RECEIPT_ALREADY_CANCELLED');
    });

    test('deniega si el recibo es de pago combinado', () {
      final decision = CancellationRequestPolicy.canCreateReceiptRequest(
        enabled: true,
        isDeleted: false,
        isMixedPayment: true,
        hasPendingRequest: false,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY');
    });

    test('deniega si ya existe una solicitud pendiente', () {
      final decision = CancellationRequestPolicy.canCreateReceiptRequest(
        enabled: true,
        isDeleted: false,
        isMixedPayment: false,
        hasPendingRequest: true,
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_REQUEST_ALREADY_PENDING');
    });
  });

  group('CancellationRequestPolicy.canReview', () {
    test('permite revisar solicitud pendiente a un admin', () {
      final decision = CancellationRequestPolicy.canReview(
        currentStatus: CancellationRequestStatus.pending,
        reviewerRole: 'admin',
      );

      expect(decision.allowed, isTrue);
    });

    test('deniega si no está pendiente', () {
      final decision = CancellationRequestPolicy.canReview(
        currentStatus: CancellationRequestStatus.approved,
        reviewerRole: 'admin',
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_REQUEST_NOT_PENDING');
    });

    test('deniega si el revisor no es admin', () {
      final decision = CancellationRequestPolicy.canReview(
        currentStatus: CancellationRequestStatus.pending,
        reviewerRole: 'staff',
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_REVIEW_FORBIDDEN');
    });
  });

  group('CancellationRequestPolicy.canCancelOwnRequest', () {
    test('permite cancelar al solicitante si está pendiente', () {
      final decision = CancellationRequestPolicy.canCancelOwnRequest(
        currentStatus: CancellationRequestStatus.pending,
        requesterId: 'user-1',
        actorId: 'user-1',
        actorRole: 'staff',
      );

      expect(decision.allowed, isTrue);
    });

    test('permite cancelar a un admin aunque no sea el solicitante', () {
      final decision = CancellationRequestPolicy.canCancelOwnRequest(
        currentStatus: CancellationRequestStatus.pending,
        requesterId: 'user-1',
        actorId: 'admin-1',
        actorRole: 'admin',
      );

      expect(decision.allowed, isTrue);
    });

    test('deniega si la solicitud no está pendiente', () {
      final decision = CancellationRequestPolicy.canCancelOwnRequest(
        currentStatus: CancellationRequestStatus.rejected,
        requesterId: 'user-1',
        actorId: 'user-1',
        actorRole: 'staff',
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_REQUEST_NOT_PENDING');
    });

    test('deniega a otro usuario no admin', () {
      final decision = CancellationRequestPolicy.canCancelOwnRequest(
        currentStatus: CancellationRequestStatus.pending,
        requesterId: 'user-1',
        actorId: 'user-2',
        actorRole: 'staff',
      );

      expect(decision.allowed, isFalse);
      expect(decision.code, 'CANCELLATION_CANCEL_FORBIDDEN');
    });
  });
}
