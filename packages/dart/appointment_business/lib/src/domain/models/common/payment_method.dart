/// Métodos de pago usados en recibos y tramos combinados.
abstract final class PaymentMethod {
  static const String cash = 'cash';
  static const String transfer = 'transfer';
  static const String card = 'card';
  static const String check = 'check';
  static const String other = 'other';

  static const List<String> values = [cash, transfer, card, check, other];
}
