class CashMovementQueryParams {
  final String? type;
  final String? branchId;
  final String? createdBy;
  final int? startDate;
  final int? endDate;
  final int? limit;
  final int? offset;

  const CashMovementQueryParams({
    this.type,
    this.branchId,
    this.createdBy,
    this.startDate,
    this.endDate,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (type != null) map['type'] = type!;
    if (branchId != null) map['branchId'] = branchId!;
    if (createdBy != null) map['createdBy'] = createdBy!;
    if (startDate != null) map['startDate'] = startDate.toString();
    if (endDate != null) map['endDate'] = endDate.toString();
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
