/// Totales agregados de facturas (importes en centavos).
class InvoiceTotals {
  const InvoiceTotals({
    this.count = 0,
    this.total = 0,
    this.totalCost = 0,
    this.amountPaid = 0,
    this.totalRemaining = 0,
  });

  final int count;
  final int total;
  final int totalCost;
  final int amountPaid;
  final int totalRemaining;

  factory InvoiceTotals.fromJson(Map<String, dynamic> json) {
    return InvoiceTotals(
      count: (json['count'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      totalCost: (json['totalCost'] as num?)?.toInt() ?? 0,
      amountPaid: (json['amountPaid'] as num?)?.toInt() ?? 0,
      totalRemaining: (json['totalRemaining'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'count': count,
    'total': total,
    'totalCost': totalCost,
    'amountPaid': amountPaid,
    'totalRemaining': totalRemaining,
  };
}

/// Totales de facturas agrupados por tipo de pago.
class InvoicePaymentTypeTotal {
  const InvoicePaymentTypeTotal({
    this.paymentType = '',
    this.count = 0,
    this.total = 0,
  });

  final String paymentType;
  final int count;
  final int total;

  factory InvoicePaymentTypeTotal.fromJson(Map<String, dynamic> json) {
    return InvoicePaymentTypeTotal(
      paymentType: json['paymentType'] as String? ?? '',
      count: (json['count'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'paymentType': paymentType,
    'count': count,
    'total': total,
  };
}

/// Resumen de ventas de un producto (cantidades e importes en centavos).
class ProductSalesSummary {
  const ProductSalesSummary({
    this.productId = '',
    this.name = '',
    this.quantity = 0,
    this.total = 0,
    this.totalCost = 0,
  });

  final String productId;
  final String name;
  final int quantity;
  final int total;
  final int totalCost;

  factory ProductSalesSummary.fromJson(Map<String, dynamic> json) {
    return ProductSalesSummary(
      productId: json['productId'] as String? ?? '',
      name: json['name'] as String? ?? '',
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      totalCost: (json['totalCost'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'productId': productId,
    'name': name,
    'quantity': quantity,
    'total': total,
    'totalCost': totalCost,
  };
}

/// Resumen total de un producto específico.
class ProductSalesTotal extends ProductSalesSummary {
  const ProductSalesTotal({
    super.productId,
    super.name,
    super.quantity,
    super.total,
    super.totalCost,
  });

  factory ProductSalesTotal.fromJson(Map<String, dynamic> json) {
    return ProductSalesTotal(
      productId: json['productId'] as String? ?? '',
      name: json['name'] as String? ?? '',
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      totalCost: (json['totalCost'] as num?)?.toInt() ?? 0,
    );
  }
}
