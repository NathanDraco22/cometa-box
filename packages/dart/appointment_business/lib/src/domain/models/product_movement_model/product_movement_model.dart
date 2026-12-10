/// Dirección del movimiento de inventario.
enum ProductMovementType {
  movementIn('in'),
  movementOut('out');

  const ProductMovementType(this.apiValue);

  final String apiValue;

  static ProductMovementType fromJson(
    String? value, {
    ProductMovementType fallback = ProductMovementType.movementIn,
  }) {
    if (value == null) return fallback;

    final normalized = value.trim().toLowerCase().replaceAll('_', '');
    for (final type in ProductMovementType.values) {
      if (type.apiValue.toLowerCase().replaceAll('_', '') == normalized ||
          type.name.toLowerCase() == normalized) {
        return type;
      }
    }
    return fallback;
  }
}

/// Subtipo u operación origen del movimiento de inventario.
enum ProductMovementSubType {
  add('add'),
  remove('remove'),
  invoice('invoice'),
  invoiceCancellation('invoice_cancellation'),
  devolution('devolution'),
  devolutionCancellation('devolution_cancellation');

  const ProductMovementSubType(this.apiValue);

  final String apiValue;

  static ProductMovementSubType fromJson(
    String? value, {
    ProductMovementSubType fallback = ProductMovementSubType.add,
  }) {
    if (value == null) return fallback;

    final normalized = value.trim().toLowerCase().replaceAll('_', '');
    for (final subType in ProductMovementSubType.values) {
      if (subType.apiValue.toLowerCase().replaceAll('_', '') == normalized ||
          subType.name.toLowerCase() == normalized) {
        return subType;
      }
    }
    return fallback;
  }
}

/// Movimiento de producto de solo lectura tal como lo devuelve el servidor.
class ProductMovementInDb {
  const ProductMovementInDb({
    required this.id,
    this.branchId = 'ORIGIN_BRANCH',
    this.documentId,
    required this.productId,
    this.productName = '',
    this.type = ProductMovementType.movementIn,
    this.subType = ProductMovementSubType.add,
    this.quantity = 0,
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final String branchId;
  final String? documentId;
  final String productId;
  final String productName;
  final ProductMovementType type;
  final ProductMovementSubType subType;
  final int quantity;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  factory ProductMovementInDb.fromJson(Map<String, dynamic> json) {
    return ProductMovementInDb(
      id: json['id'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      documentId: json['documentId'] as String?,
      productId: json['productId'] as String? ?? '',
      productName: json['productName'] as String? ?? '',
      type: ProductMovementType.fromJson(json['type'] as String?),
      subType: ProductMovementSubType.fromJson(json['subType'] as String?),
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
      isDeleted: json['isDeleted'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'branchId': branchId,
    'documentId': documentId,
    'productId': productId,
    'productName': productName,
    'type': type.apiValue,
    'subType': subType.apiValue,
    'quantity': quantity,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
