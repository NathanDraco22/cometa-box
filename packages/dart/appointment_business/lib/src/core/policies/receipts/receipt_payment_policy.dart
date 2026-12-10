import '../../../domain/models/app_setting/app_setting.dart';
import '../../../domain/models/common/common.dart';
import '../../../domain/models/receipt_model/receipt_model.dart';
import '../common/policy_decision.dart';

/// Validaciones puras de un recibo de cobro/abono.
///
/// Espeja `core/policies/receipts/receipt_payment_policy.py`.
final class ReceiptPaymentPolicy {
  const ReceiptPaymentPolicy._();

  /// Alias de [validate] para mantener la paridad con el nombre Python.
  static PolicyDecision evaluate({
    required int total,
    required List<AppliedInvoice> appliedInvoices,
    required String paymentMethod,
    required String bankReference,
    PaymentDetail? paymentDetail,
    required AppSettingModel settings,
  }) {
    return validate(
      total: total,
      appliedInvoices: appliedInvoices,
      paymentMethod: paymentMethod,
      bankReference: bankReference,
      paymentDetail: paymentDetail,
      settings: settings,
    );
  }

  static PolicyDecision validate({
    required int total,
    required List<AppliedInvoice> appliedInvoices,
    required String paymentMethod,
    required String bankReference,
    PaymentDetail? paymentDetail,
    required AppSettingModel settings,
  }) {
    if (!settings.enableBillingModule) {
      return const PolicyDecision.deny(
        code: 'BILLING_MODULE_DISABLED',
        reason: 'El módulo de facturación y recibos está desactivado.',
      );
    }

    if (total <= 0) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'El total del recibo debe ser mayor a cero.',
      );
    }

    if (appliedInvoices.length != 1) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'El recibo debe aplicarse a exactamente una factura.',
      );
    }

    var appliedSum = 0;
    for (final appliedInvoice in appliedInvoices) {
      if (appliedInvoice.invoiceId.trim().isEmpty ||
          appliedInvoice.amountApplied <= 0) {
        return const PolicyDecision.deny(
          code: 'RECEIPT_PAYMENT_INVALID',
          reason: 'Cada factura aplicada requiere un monto mayor a cero.',
        );
      }
      appliedSum += appliedInvoice.amountApplied;
    }

    if (appliedSum != total) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'La suma aplicada a las facturas debe coincidir con el total.',
      );
    }

    if ((paymentMethod == PaymentMethod.card ||
            paymentMethod == PaymentMethod.transfer) &&
        bankReference.trim().isEmpty) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'La referencia bancaria es obligatoria para tarjeta o transferencia.',
      );
    }

    if (paymentDetail == null) {
      return const PolicyDecision.allow();
    }

    if (paymentMethod != PaymentMethod.cash) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason:
            'El detalle de pago en efectivo solo aplica al método efectivo.',
      );
    }

    if (paymentDetail.tenderedAmount < 0 || paymentDetail.changeAmount < 0) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'Los montos del pago no pueden ser negativos.',
      );
    }

    final paidCurrency = paymentDetail.paidCurrency.trim().toUpperCase();
    final primaryCurrency = settings.currency.code;
    final secondaryCurrency = settings.secondaryCurrency.code;

    if (paidCurrency != primaryCurrency && paidCurrency != secondaryCurrency) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'La moneda del pago no está habilitada.',
      );
    }

    if (paidCurrency == secondaryCurrency &&
        !settings.allowSecondaryCurrencyPayment) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'El pago en moneda secundaria está desactivado.',
      );
    }

    final isSecondary = paidCurrency == secondaryCurrency;

    if (isSecondary && settings.exchangeRate <= 0) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'No hay una tasa de cambio válida configurada.',
      );
    }

    final exchangeRate = paymentDetail.exchangeRate;
    if (isSecondary && exchangeRate <= 0) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'La tasa de cambio del pago no es válida.',
      );
    }

    final converted = isSecondary
        ? (paymentDetail.tenderedAmount * exchangeRate + 0.5).floor()
        : paymentDetail.tenderedAmount;

    if (converted < total) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'El monto recibido no cubre el total del recibo.',
      );
    }

    if (paymentDetail.changeAmount != converted - total) {
      return const PolicyDecision.deny(
        code: 'RECEIPT_PAYMENT_INVALID',
        reason: 'El vuelto no coincide con el monto recibido menos el total.',
      );
    }

    return const PolicyDecision.allow();
  }
}
