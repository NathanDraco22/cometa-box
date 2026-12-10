import 'product_item.dart';

/// Línea de una factura (importes unitarios y totales en centavos).
class SaleItem {
  const SaleItem({
    this.product = const ProductItem(),
    this.selectedPrice = 1,
    this.quantity = 0,
    this.cost = 0,
    this.price = 0,
    this.subTotal = 0,
    this.discountType,
    this.discountValue = 0,
    this.totalDiscount = 0,
    this.iva = 0,
    this.total = 0,
    this.invoiceItemIndex,
  });

  final ProductItem product;

  /// Nivel de precio elegido: `1`, `2` o `3`.
  final int selectedPrice;

  final int quantity;

  /// Costo unitario en centavos.
  final int cost;

  /// Precio unitario en centavos.
  final int price;

  /// `quantity * price` en centavos.
  final int subTotal;

  final String? discountType;

  /// Valor del descuento: porcentaje (0..100) o monto en centavos.
  final int discountValue;

  final int totalDiscount;
  final int iva;

  /// `subTotal - totalDiscount + iva` en centavos.
  final int total;

  /// Posición de la línea dentro de la factura.
  final int? invoiceItemIndex;

  factory SaleItem.fromJson(Map<String, dynamic> json) {
    final rawProduct = json['product'];

    return SaleItem(
      product: rawProduct is Map
          ? ProductItem.fromJson(Map<String, dynamic>.from(rawProduct))
          : const ProductItem(),
      selectedPrice: (json['selectedPrice'] as num?)?.toInt() ?? 1,
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      cost: (json['cost'] as num?)?.toInt() ?? 0,
      price: (json['price'] as num?)?.toInt() ?? 0,
      subTotal: (json['subTotal'] as num?)?.toInt() ?? 0,
      discountType: json['discountType'] as String?,
      discountValue: (json['discountValue'] as num?)?.toInt() ?? 0,
      totalDiscount: (json['totalDiscount'] as num?)?.toInt() ?? 0,
      iva: (json['iva'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      invoiceItemIndex: (json['invoiceItemIndex'] as num?)?.toInt(),
    );
  }

  Map<String, dynamic> toJson() => {
    'product': product.toJson(),
    'selectedPrice': selectedPrice,
    'quantity': quantity,
    'cost': cost,
    'price': price,
    'subTotal': subTotal,
    'discountType': discountType,
    'discountValue': discountValue,
    'totalDiscount': totalDiscount,
    'iva': iva,
    'total': total,
    'invoiceItemIndex': invoiceItemIndex,
  };
}
