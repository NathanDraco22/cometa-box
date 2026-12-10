class ProductQueryParams {
  final String? productType;
  final bool? onlyInventory;
  final bool? isActive;
  final String? categoryName;
  final int? limit;
  final int? offset;

  const ProductQueryParams({
    this.productType,
    this.onlyInventory,
    this.isActive,
    this.categoryName,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (productType != null) map['productType'] = productType!;
    if (onlyInventory != null) {
      map['onlyInventory'] = onlyInventory.toString();
    }
    if (isActive != null) map['isActive'] = isActive.toString();
    if (categoryName != null) map['categoryName'] = categoryName!;
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
