import '../../../domain/models/app_setting/app_setting.dart';
import '../../../domain/models/common/common.dart';
import '../common/policy_decision.dart';

/// Validaciones puras del pago declarado al completar una factura.
final class InvoicePaymentPolicy {
  const InvoicePaymentPolicy._();

  static PolicyDecision validate({
    required String paymentType,
    required String bankReference,
    PaymentDetail? paymentDetail,
    required AppSettingModel settings,
    required int total,
  }) {
    if (!settings.enableBillingModule) {
      return const PolicyDecision.deny(
        code: 'BILLING_MODULE_DISABLED',
        reason: 'El módulo de facturación está desactivado.',
      );
    }

    if (paymentType == PaymentType.mixed && !settings.useMixedPayments) {
      return const PolicyDecision.deny(
        code: 'MIXED_PAYMENT_INVALID',
        reason: 'Los pagos combinados están desactivados.',
      );
    }

    if ((paymentType == PaymentType.card ||
            paymentType == PaymentType.transfer) &&
        bankReference.trim().isEmpty) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'La referencia bancaria es obligatoria para tarjeta o transferencia.',
      );
    }

    if (paymentDetail == null) {
      return const PolicyDecision.allow();
    }

    if (paymentType != PaymentType.cash) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'El detalle de pago en efectivo solo aplica al tipo de pago efectivo.',
      );
    }

    if (total <= 0) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason:
            'No se espera detalle de pago para una factura sin cobro efectivo.',
      );
    }

    final paidCurrency = paymentDetail.paidCurrency.trim().toUpperCase();
    final primaryCurrency = settings.currency.code;
    final secondaryCurrency = settings.secondaryCurrency.code;

    if (paidCurrency != primaryCurrency && paidCurrency != secondaryCurrency) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'La moneda del pago no está habilitada.',
      );
    }

    if (paidCurrency == secondaryCurrency &&
        !settings.allowSecondaryCurrencyPayment) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'El pago en moneda secundaria está desactivado.',
      );
    }

    if (paymentDetail.tenderedAmount < 0 || paymentDetail.changeAmount < 0) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'Los montos del pago no pueden ser negativos.',
      );
    }

    final isSecondary = paidCurrency == secondaryCurrency;
    final exchangeRate = paymentDetail.exchangeRate;

    if (isSecondary && settings.exchangeRate <= 0) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'No hay una tasa de cambio válida configurada.',
      );
    }

    final converted = isSecondary
        ? (paymentDetail.tenderedAmount * exchangeRate + 0.5).floor()
        : paymentDetail.tenderedAmount;

    if (converted < total) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'El monto recibido no cubre el total de la factura.',
      );
    }

    if (paymentDetail.changeAmount != converted - total) {
      return const PolicyDecision.deny(
        code: 'INVOICE_PAYMENT_INVALID',
        reason: 'El vuelto no coincide con el monto recibido menos el total.',
      );
    }

    return const PolicyDecision.allow();
  }
}
