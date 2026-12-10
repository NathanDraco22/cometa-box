import '../../../domain/models/common/common.dart';

/// Resultado de evaluar un pago combinado.
final class MixedPaymentDecision {
  const MixedPaymentDecision({
    required this.allowed,
    this.code,
    this.reason,
    this.changeAmount = 0,
    this.appliedAmounts = const [],
  });

  const MixedPaymentDecision.allow({
    this.changeAmount = 0,
    this.appliedAmounts = const [],
  }) : allowed = true,
       code = null,
       reason = null;

  const MixedPaymentDecision.deny({required this.code, required this.reason})
    : allowed = false,
      changeAmount = 0,
      appliedAmounts = const [];

  final bool allowed;
  final String? code;
  final String? reason;

  /// Excedente que debe devolverse como vuelto, en centavos.
  final int changeAmount;

  /// Monto aplicado a la factura por cada tramo, en el orden recibido y en
  /// centavos. Al tramo en efectivo se le descuenta el vuelto.
  final List<int> appliedAmounts;

  bool get isDenied => !allowed;
}

/// Reglas puras de un pago combinado (efectivo, tarjeta o transferencia).
final class MixedPaymentPolicy {
  const MixedPaymentPolicy._();

  static const Set<String> allowedMethods = {
    MixedPaymentMethod.cash,
    MixedPaymentMethod.card,
    MixedPaymentMethod.transfer,
  };

  static MixedPaymentDecision evaluate({
    required String paymentType,
    required int total,
    required List<MixedPaymentPart> parts,
  }) {
    if (paymentType != PaymentType.mixed) {
      if (parts.isNotEmpty) {
        return const MixedPaymentDecision.deny(
          code: 'MIXED_PAYMENT_INVALID',
          reason:
              'Solo un pago combinado puede incluir tramos de pago múltiples.',
        );
      }
      return const MixedPaymentDecision.allow();
    }

    if (parts.length < 2) {
      return const MixedPaymentDecision.deny(
        code: 'MIXED_PAYMENT_INVALID',
        reason: 'El pago combinado requiere al menos dos tramos.',
      );
    }

    final methods = <String>{};
    var sum = 0;

    for (final part in parts) {
      if (!allowedMethods.contains(part.method)) {
        return const MixedPaymentDecision.deny(
          code: 'MIXED_PAYMENT_INVALID',
          reason: 'El método del tramo no es válido para un pago combinado.',
        );
      }
      if (!methods.add(part.method)) {
        return const MixedPaymentDecision.deny(
          code: 'MIXED_PAYMENT_INVALID',
          reason: 'No se puede repetir un método en un pago combinado.',
        );
      }
      if (part.amount <= 0) {
        return const MixedPaymentDecision.deny(
          code: 'MIXED_PAYMENT_INVALID',
          reason:
              'Cada tramo del pago combinado debe tener un monto mayor a cero.',
        );
      }
      methods.add(part.method);
      sum += part.amount;
    }

    if (sum < total) {
      return const MixedPaymentDecision.deny(
        code: 'MIXED_PAYMENT_INVALID',
        reason: 'La suma de los tramos no cubre el total de la factura.',
      );
    }

    final changeAmount = sum - total;
    if (changeAmount > 0) {
      final cashPart = parts
          .where((part) => part.method == MixedPaymentMethod.cash)
          .firstOrNull;
      if (cashPart == null || cashPart.amount <= changeAmount) {
        return const MixedPaymentDecision.deny(
          code: 'MIXED_PAYMENT_INVALID',
          reason: 'El excedente solo puede devolverse si el tramo en efectivo lo cubre.',
        );
      }
    }

    final appliedAmounts = <int>[];
    for (final part in parts) {
      if (part.method == MixedPaymentMethod.cash && changeAmount > 0) {
        appliedAmounts.add(part.amount - changeAmount);
      } else {
        appliedAmounts.add(part.amount);
      }
    }

    return MixedPaymentDecision.allow(
      changeAmount: changeAmount,
      appliedAmounts: appliedAmounts,
    );
  }
}
