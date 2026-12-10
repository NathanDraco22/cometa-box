import '../product_model/product_model.dart';

/// Snapshot ligero del producto dentro de una factura.
class ProductItem {
  const ProductItem({
    this.id = '',
    this.name = '',
    this.code = '',
    this.unitName = 'unidad',
    this.brandName = '',
    this.categoryName,
    this.tags = const [],
    this.productType = ProductType.item,
    this.mainImage = '',
    this.hasIva = false,
  });

  final String id;
  final String name;
  final String code;
  final String unitName;
  final String brandName;
  final String? categoryName;
  final List<String> tags;
  final ProductType productType;
  final String mainImage;

  /// Indica si el producto paga IVA al facturarse.
  final bool hasIva;

  factory ProductItem.fromJson(Map<String, dynamic> json) {
    final rawProductType = json['productType'];

    return ProductItem(
      id: json['id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      code: json['code'] as String? ?? '',
      unitName: json['unitName'] as String? ?? 'unidad',
      brandName: json['brandName'] as String? ?? '',
      categoryName: json['categoryName'] as String?,
      tags:
          (json['tags'] as List<dynamic>?)?.whereType<String>().toList() ??
          const [],
      productType: ProductType.fromJson(
        rawProductType is String ? rawProductType : null,
      ),
      mainImage: json['mainImage'] as String? ?? '',
      hasIva: json['hasIva'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'name': name,
    'code': code,
    'unitName': unitName,
    'brandName': brandName,
    'categoryName': categoryName,
    'tags': tags,
    'productType': productType.apiValue,
    'mainImage': mainImage,
    'hasIva': hasIva,
  };
}
