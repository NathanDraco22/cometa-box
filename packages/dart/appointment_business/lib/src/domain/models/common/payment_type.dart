/// Tipos de pago aceptados por el contrato de facturación.
abstract final class PaymentType {
  static const String cash = 'cash';
  static const String credit = 'credit';
  static const String transfer = 'transfer';
  static const String card = 'card';
  static const String check = 'check';
  static const String other = 'other';
  static const String mixed = 'mixed';

  static const List<String> values = [
    cash,
    credit,
    transfer,
    card,
    check,
    other,
    mixed,
  ];
}
