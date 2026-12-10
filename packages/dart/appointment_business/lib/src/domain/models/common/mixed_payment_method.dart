/// Métodos permitidos dentro de un pago combinado.
abstract final class MixedPaymentMethod {
  static const String cash = 'cash';
  static const String card = 'card';
  static const String transfer = 'transfer';

  static const List<String> values = [cash, card, transfer];
}
