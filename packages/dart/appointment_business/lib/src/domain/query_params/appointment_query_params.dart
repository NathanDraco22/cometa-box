class AppointmentQueryParams {
  final String? search;
  final int? startFrom;
  final int? startTo;
  final bool? expandRecurrence;
  final String? assignedUserId;
  final String? status;
  final String? branchId;
  final int? limit;
  final int? offset;

  const AppointmentQueryParams({
    this.search,
    this.startFrom,
    this.startTo,
    this.expandRecurrence,
    this.assignedUserId,
    this.status,
    this.branchId,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (search != null) map['search'] = search!;
    if (startFrom != null) map['startFrom'] = startFrom.toString();
    if (startTo != null) map['startTo'] = startTo.toString();
    if (expandRecurrence != null) {
      map['expandRecurrence'] = expandRecurrence.toString();
    }
    if (assignedUserId != null) {
      map['assignedUserId'] = assignedUserId!;
    }
    if (status != null) map['status'] = status!;
    if (branchId != null) map['branchId'] = branchId!;
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
