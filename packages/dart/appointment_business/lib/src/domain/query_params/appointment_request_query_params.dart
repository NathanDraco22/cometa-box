class AppointmentRequestQueryParams {
  final String? search;
  final String? status;
  final String? branchId;
  final int? limit;
  final int? offset;

  const AppointmentRequestQueryParams({
    this.search,
    this.status,
    this.branchId,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (search != null) map['search'] = search!;
    if (status != null) map['status'] = status!;
    if (branchId != null) map['branchId'] = branchId!;
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
