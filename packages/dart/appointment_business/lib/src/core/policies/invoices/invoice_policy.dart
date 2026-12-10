import '../../../domain/models/common/common.dart';
import '../../../domain/models/invoice_model/invoice_model.dart';
import '../../../domain/models/product_model/product_model.dart';
import '../common/policy_decision.dart';

/// Decisiones puras sobre el ciclo de vida y los pagos de una factura.
final class InvoicePolicy {
  const InvoicePolicy({
    this.status = InvoiceStatus.draft,
    this.financialStatus = FinancialStatus.pending,
    this.total = 0,
    this.amountPaid = 0,
    this.saleItemsCount = 0,
  });

  final String status;
  final String financialStatus;
  final int total;
  final int amountPaid;
  final int saleItemsCount;

  PolicyDecision canEdit() {
    if (status != InvoiceStatus.draft) {
      return const PolicyDecision.deny(
        code: 'INVOICE_NOT_DRAFT',
        reason: 'Solo se pueden editar facturas en estado borrador.',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision canComplete() {
    if (status != InvoiceStatus.draft) {
      return const PolicyDecision.deny(
        code: 'INVOICE_NOT_DRAFT',
        reason: 'Solo se pueden completar facturas en estado borrador.',
      );
    }
    if (saleItemsCount <= 0) {
      return const PolicyDecision.deny(
        code: 'INVOICE_EMPTY_ITEMS',
        reason: 'No se puede completar una factura sin ítems.',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision canCancel() {
    if (status == InvoiceStatus.cancelled) {
      return const PolicyDecision.deny(
        code: 'INVOICE_ALREADY_CANCELLED',
        reason: 'La factura ya se encuentra cancelada.',
      );
    }
    if (status == InvoiceStatus.draft || status == InvoiceStatus.completed) {
      return const PolicyDecision.allow();
    }
    return const PolicyDecision.deny(
      code: 'INVOICE_NOT_DRAFT',
      reason: 'Solo se pueden cancelar facturas en borrador o completadas.',
    );
  }

  PolicyDecision canReceivePayment(int amount) {
    if (status != InvoiceStatus.completed) {
      return const PolicyDecision.deny(
        code: 'INVOICE_NOT_COMPLETED',
        reason: 'Solo se pueden aplicar pagos a facturas completadas.',
      );
    }
    if (financialStatus == FinancialStatus.paid) {
      return const PolicyDecision.deny(
        code: 'INVOICE_ALREADY_PAID',
        reason: 'La factura ya se encuentra pagada en su totalidad.',
      );
    }
    if (amount <= 0 || amount > totalRemaining) {
      return const PolicyDecision.deny(
        code: 'PAYMENT_EXCEEDS_REMAINING',
        reason:
            'El monto debe ser mayor que cero y no superar el saldo pendiente.',
      );
    }
    return const PolicyDecision.allow();
  }

  int get totalRemaining => (total - amountPaid) < 0 ? 0 : total - amountPaid;

  static String computeFinancialStatus(int total, int amountPaid) {
    if (amountPaid <= 0) {
      return total == 0 ? FinancialStatus.paid : FinancialStatus.pending;
    }
    if (amountPaid < total) return FinancialStatus.partiallyPaid;
    return FinancialStatus.paid;
  }

  static bool shouldAffectStock(SaleItem item) {
    return item.product.productType == ProductType.item;
  }
}
