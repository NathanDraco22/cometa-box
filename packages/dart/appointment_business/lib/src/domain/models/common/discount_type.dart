/// Formas de expresar un descuento.
abstract final class DiscountType {
  static const String percentage = 'percentage';
  static const String amount = 'amount';

  static const List<String> values = [percentage, amount];
}
