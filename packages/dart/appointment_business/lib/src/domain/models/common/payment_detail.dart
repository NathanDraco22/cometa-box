/// Detalle de un pago en efectivo (monto recibido, tasa y vuelto).
///
/// Todos los importes monetarios están en centavos.
class PaymentDetail {
  const PaymentDetail({
    this.paidCurrency = '',
    this.tenderedAmount = 0,
    this.exchangeRate = 1,
    this.changeAmount = 0,
  });

  /// Código ISO de la moneda en que se recibió el efectivo.
  final String paidCurrency;

  /// Monto entregado por el cliente, en centavos de [paidCurrency].
  final int tenderedAmount;

  /// Tasa de conversión hacia la moneda principal; `1` para la principal.
  final double exchangeRate;

  /// Vuelto entregado, en centavos de la moneda principal.
  final int changeAmount;

  factory PaymentDetail.fromJson(Map<String, dynamic> json) {
    return PaymentDetail(
      paidCurrency: json['paidCurrency'] as String? ?? '',
      tenderedAmount: (json['tenderedAmount'] as num?)?.toInt() ?? 0,
      exchangeRate: (json['exchangeRate'] as num?)?.toDouble() ?? 1,
      changeAmount: (json['changeAmount'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'paidCurrency': paidCurrency,
    'tenderedAmount': tenderedAmount,
    'exchangeRate': exchangeRate,
    'changeAmount': changeAmount,
  };
}
