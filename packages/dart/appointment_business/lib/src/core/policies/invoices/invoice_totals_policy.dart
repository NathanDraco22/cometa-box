import '../../../domain/models/common/common.dart';

/// Desglose de totales calculado para una factura (centavos).
final class InvoiceTotalsBreakdown {
  const InvoiceTotalsBreakdown({
    this.items = const [],
    this.subTotal = 0,
    this.itemDiscounts = 0,
    this.invoiceDiscount = 0,
    this.totalIva = 0,
    this.totalCost = 0,
    this.total = 0,
  });

  final List<SaleItem> items;
  final int subTotal;
  final int itemDiscounts;
  final int invoiceDiscount;
  final int totalIva;
  final int totalCost;
  final int total;
}

/// Cálculo puro de importes de factura en centavos.
final class InvoiceTotalsPolicy {
  const InvoiceTotalsPolicy._();

  /// Redondeo half-up usado por el backend.
  static int _halfUp(double value) => (value + 0.5).floor();

  static int _percentage(int value) {
    if (value < 0) return 0;
    if (value > 100) return 100;
    return value;
  }

  /// Recalcula los campos derivados de cada línea.
  static List<SaleItem> normalizeSaleItems(
    List<SaleItem> items,
    double taxRate,
  ) {
    return items.map((item) {
      final subTotal = item.quantity * item.price;
      final totalDiscount = _lineDiscount(
        subTotal,
        item.discountType,
        item.discountValue,
      );
      final taxableBase = subTotal - totalDiscount;
      final iva = item.product.hasIva
          ? _halfUp(taxableBase * taxRate / 100)
          : 0;

      return SaleItem(
        product: item.product,
        selectedPrice: item.selectedPrice,
        quantity: item.quantity,
        cost: item.cost,
        price: item.price,
        subTotal: subTotal,
        discountType: item.discountType,
        discountValue: item.discountValue,
        totalDiscount: totalDiscount,
        iva: iva,
        total: subTotal - totalDiscount + iva,
        invoiceItemIndex: item.invoiceItemIndex,
      );
    }).toList();
  }

  /// Calcula los totales de una factura a partir de líneas ya normalizadas.
  static InvoiceTotalsBreakdown calculateInvoiceTotals(
    List<SaleItem> items,
    String? discountType,
    int discountValue,
  ) {
    var subTotal = 0;
    var itemDiscounts = 0;
    var totalIva = 0;
    var totalCost = 0;
    var itemsTotal = 0;

    for (final item in items) {
      subTotal += item.subTotal;
      itemDiscounts += item.totalDiscount;
      totalIva += item.iva;
      totalCost += item.cost * item.quantity;
      itemsTotal += item.total;
    }

    final invoiceDiscount = _globalDiscount(
      itemsTotal,
      discountType,
      discountValue,
    );
    final total = itemsTotal - invoiceDiscount;

    return InvoiceTotalsBreakdown(
      items: items,
      subTotal: subTotal,
      itemDiscounts: itemDiscounts,
      invoiceDiscount: invoiceDiscount,
      totalIva: totalIva,
      totalCost: totalCost,
      total: total < 0 ? 0 : total,
    );
  }

  static int _lineDiscount(int subTotal, String? discountType, int value) {
    if (value <= 0) return 0;
    if (discountType == DiscountType.percentage) {
      return _halfUp(subTotal * _percentage(value) / 100);
    }
    if (discountType == DiscountType.amount) {
      return value > subTotal ? subTotal : value;
    }
    return 0;
  }

  static int _globalDiscount(int itemsTotal, String? discountType, int value) {
    if (value <= 0) return 0;
    if (discountType == DiscountType.percentage) {
      final discount = _halfUp(itemsTotal * _percentage(value) / 100);
      return discount > itemsTotal ? itemsTotal : discount;
    }
    if (discountType == DiscountType.amount) {
      return value > itemsTotal ? itemsTotal : value;
    }
    return 0;
  }
}
