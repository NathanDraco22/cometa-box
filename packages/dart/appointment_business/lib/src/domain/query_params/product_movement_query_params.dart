class ProductMovementQueryParams {
  final String? branchId;
  final String? productId;
  final String? documentId;
  final String? type;
  final String? subType;
  final int? startDate;
  final int? endDate;
  final int? limit;
  final int? offset;

  const ProductMovementQueryParams({
    this.branchId,
    this.productId,
    this.documentId,
    this.type,
    this.subType,
    this.startDate,
    this.endDate,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (branchId != null) map['branchId'] = branchId!;
    if (productId != null) map['productId'] = productId!;
    if (documentId != null) map['documentId'] = documentId!;
    if (type != null) map['type'] = type!;
    if (subType != null) map['subType'] = subType!;
    if (startDate != null) map['startDate'] = startDate.toString();
    if (endDate != null) map['endDate'] = endDate.toString();
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
