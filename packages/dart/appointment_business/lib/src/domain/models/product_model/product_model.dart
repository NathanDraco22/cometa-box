/// Tipos de producto soportados por el backend.
enum ProductType {
  item('item', true),
  nonInventory('nonInventory', false),
  service('service', false);

  const ProductType(this.apiValue, this.tracksInventory);

  /// Valor que viaja en el contrato JSON.
  final String apiValue;

  /// Solo los productos físicos (`item`) llevan inventario.
  final bool tracksInventory;

  /// Normaliza un valor del contrato; cualquier valor desconocido cae en
  /// [fallback].
  static ProductType fromJson(
    String? value, {
    ProductType fallback = ProductType.item,
  }) {
    if (value == null) return fallback;

    final normalized = value.trim().toLowerCase().replaceAll('_', '');
    for (final type in ProductType.values) {
      if (type.apiValue.toLowerCase().replaceAll('_', '') == normalized ||
          type.name.toLowerCase() == normalized) {
        return type;
      }
    }
    return fallback;
  }
}

/// Costo, existencias y precios de un producto (importes en centavos).
class ProductAccount {
  const ProductAccount({
    this.cost = 0,
    this.quantity = 0,
    this.price1 = 0,
    this.price2 = 0,
    this.price3 = 0,
  });

  final int cost;
  final int quantity;
  final int price1;
  final int price2;
  final int price3;

  factory ProductAccount.fromJson(Map<String, dynamic> json) {
    return ProductAccount(
      cost: (json['cost'] as num?)?.toInt() ?? 0,
      quantity: (json['quantity'] as num?)?.toInt() ?? 0,
      price1: (json['price1'] as num?)?.toInt() ?? 0,
      price2: (json['price2'] as num?)?.toInt() ?? 0,
      price3: (json['price3'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'cost': cost,
    'quantity': quantity,
    'price1': price1,
    'price2': price2,
    'price3': price3,
  };

  ProductAccount copyWith({
    int? cost,
    int? quantity,
    int? price1,
    int? price2,
    int? price3,
  }) {
    return ProductAccount(
      cost: cost ?? this.cost,
      quantity: quantity ?? this.quantity,
      price1: price1 ?? this.price1,
      price2: price2 ?? this.price2,
      price3: price3 ?? this.price3,
    );
  }

  @override
  bool operator ==(Object other) {
    return identical(this, other) ||
        other is ProductAccount &&
            other.cost == cost &&
            other.quantity == quantity &&
            other.price1 == price1 &&
            other.price2 == price2 &&
            other.price3 == price3;
  }

  @override
  int get hashCode => Object.hash(cost, quantity, price1, price2, price3);

  @override
  String toString() {
    return 'ProductAccount(cost: $cost, quantity: $quantity, '
        'price1: $price1, price2: $price2, price3: $price3)';
  }
}

/// Actualización parcial de [ProductAccount]; solo envía campos no nulos.
class UpdateProductAccount {
  const UpdateProductAccount({
    this.cost,
    this.quantity,
    this.price1,
    this.price2,
    this.price3,
  });

  final int? cost;
  final int? quantity;
  final int? price1;
  final int? price2;
  final int? price3;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (cost != null) map['cost'] = cost;
    if (quantity != null) map['quantity'] = quantity;
    if (price1 != null) map['price1'] = price1;
    if (price2 != null) map['price2'] = price2;
    if (price3 != null) map['price3'] = price3;
    return map;
  }
}

class BaseProduct {
  const BaseProduct({
    required this.name,
    this.description,
    this.code = '',
    this.altCode = '',
    this.productType = ProductType.item,
    this.brandName = '',
    this.unitName = 'unidad',
    this.categoryName,
    this.tags = const [],
    this.hasIva = false,
    this.isActive = true,
    this.durationMinutes,
    this.mainImage = '',
    this.extraImages = const [],
    this.account = const ProductAccount(),
  });

  final String name;
  final String? description;
  final String code;
  final String altCode;
  final ProductType productType;
  final String brandName;
  final String unitName;
  final String? categoryName;
  final List<String> tags;
  final bool hasIva;
  final bool isActive;
  final int? durationMinutes;
  final String mainImage;
  final List<String> extraImages;
  final ProductAccount account;

  bool get tracksInventory => productType.tracksInventory;

  int effectiveQuantity(int quantity) => tracksInventory ? quantity : 0;

  String get displayCode => code.isEmpty ? '-' : code;

  factory BaseProduct.fromJson(Map<String, dynamic> json) {
    final rawProductType = json['productType'];
    final productType = ProductType.fromJson(
      rawProductType is String ? rawProductType : null,
    );
    final rawAccount = json['account'];
    final account = rawAccount is Map
        ? ProductAccount.fromJson(Map<String, dynamic>.from(rawAccount))
        : const ProductAccount();

    return BaseProduct(
      name: json['name'] as String? ?? '',
      description: json['description'] as String?,
      code: json['code'] as String? ?? '',
      altCode: json['altCode'] as String? ?? '',
      productType: productType,
      brandName: json['brandName'] as String? ?? '',
      unitName: json['unitName'] as String? ?? 'unidad',
      categoryName: json['categoryName'] as String?,
      tags:
          (json['tags'] as List<dynamic>?)?.whereType<String>().toList() ??
          const [],
      hasIva: json['hasIva'] as bool? ?? false,
      isActive: json['isActive'] as bool? ?? true,
      durationMinutes: (json['durationMinutes'] as num?)?.toInt(),
      mainImage: json['mainImage'] as String? ?? '',
      extraImages:
          (json['extraImages'] as List<dynamic>?)
              ?.whereType<String>()
              .toList() ??
          const [],
      account: productType.tracksInventory
          ? account
          : account.copyWith(quantity: 0),
    );
  }

  Map<String, dynamic> toJson() {
    final normalizedAccount = tracksInventory
        ? account
        : account.copyWith(quantity: 0);

    return {
      'name': name,
      'description': description,
      'code': code,
      'altCode': altCode,
      'productType': productType.apiValue,
      'brandName': brandName,
      'unitName': unitName,
      'categoryName': categoryName,
      'tags': tags,
      'hasIva': hasIva,
      'isActive': isActive,
      'durationMinutes': durationMinutes,
      'mainImage': mainImage,
      'extraImages': extraImages,
      'account': normalizedAccount.toJson(),
    };
  }
}

class CreateProduct extends BaseProduct {
  const CreateProduct({
    required super.name,
    super.description,
    super.code,
    super.altCode,
    super.productType,
    super.brandName,
    super.unitName,
    super.categoryName,
    super.tags,
    super.hasIva,
    super.isActive,
    super.durationMinutes,
    super.mainImage,
    super.extraImages,
    super.account,
  });
}

/// Actualización parcial de un producto; solo envía campos no nulos.
class UpdateProduct {
  const UpdateProduct({
    this.name,
    this.description,
    this.code,
    this.altCode,
    this.productType,
    this.brandName,
    this.unitName,
    this.categoryName,
    this.tags,
    this.hasIva,
    this.isActive,
    this.durationMinutes,
    this.mainImage,
    this.extraImages,
    this.account,
  });

  final String? name;
  final String? description;
  final String? code;
  final String? altCode;
  final ProductType? productType;
  final String? brandName;
  final String? unitName;
  final String? categoryName;
  final List<String>? tags;
  final bool? hasIva;
  final bool? isActive;
  final int? durationMinutes;
  final String? mainImage;
  final List<String>? extraImages;
  final UpdateProductAccount? account;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (name != null) map['name'] = name;
    if (description != null) map['description'] = description;
    if (code != null) map['code'] = code;
    if (altCode != null) map['altCode'] = altCode;
    if (productType != null) map['productType'] = productType!.apiValue;
    if (brandName != null) map['brandName'] = brandName;
    if (unitName != null) map['unitName'] = unitName;
    if (categoryName != null) map['categoryName'] = categoryName;
    if (tags != null) map['tags'] = tags;
    if (hasIva != null) map['hasIva'] = hasIva;
    if (isActive != null) map['isActive'] = isActive;
    if (durationMinutes != null) {
      map['durationMinutes'] = durationMinutes;
    }
    if (mainImage != null) map['mainImage'] = mainImage;
    if (extraImages != null) map['extraImages'] = extraImages;
    if (account != null) {
      final accountJson = account!.toJson();
      if (accountJson.isNotEmpty) map['account'] = accountJson;
    }
    return map;
  }
}

class ProductInDb extends BaseProduct {
  const ProductInDb({
    required this.id,
    required super.name,
    required this.createdAt,
    super.description,
    super.code,
    super.altCode,
    super.productType,
    super.brandName,
    super.unitName,
    super.categoryName,
    super.tags,
    super.hasIva,
    super.isActive,
    super.durationMinutes,
    super.mainImage,
    super.extraImages,
    super.account,
    this.searchPrefixes = const [],
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  factory ProductInDb.fromJson(Map<String, dynamic> json) {
    final base = BaseProduct.fromJson(json);

    return ProductInDb(
      id: json['id'] as String? ?? '',
      name: base.name,
      description: base.description,
      code: base.code,
      altCode: base.altCode,
      productType: base.productType,
      brandName: base.brandName,
      unitName: base.unitName,
      categoryName: base.categoryName,
      tags: base.tags,
      hasIva: base.hasIva,
      isActive: base.isActive,
      durationMinutes: base.durationMinutes,
      mainImage: base.mainImage,
      extraImages: base.extraImages,
      account: base.account,
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.whereType<String>()
              .toList() ??
          const [],
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
      isDeleted: json['isDeleted'] as bool? ?? false,
    );
  }

  @override
  Map<String, dynamic> toJson() => {
    ...super.toJson(),
    'id': id,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
