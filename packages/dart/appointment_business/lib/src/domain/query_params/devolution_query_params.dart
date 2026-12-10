class DevolutionQueryParams {
  final String? clientId;
  final String? branchId;
  final String? originalInvoiceId;
  final String? status;
  final int? startDate;
  final int? endDate;
  final bool? excludeCancelled;
  final int? limit;
  final int? offset;

  const DevolutionQueryParams({
    this.clientId,
    this.branchId,
    this.originalInvoiceId,
    this.status,
    this.startDate,
    this.endDate,
    this.excludeCancelled,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (clientId != null) map['clientId'] = clientId!;
    if (branchId != null) map['branchId'] = branchId!;
    if (originalInvoiceId != null) {
      map['originalInvoiceId'] = originalInvoiceId!;
    }
    if (status != null) map['status'] = status!;
    if (startDate != null) map['startDate'] = startDate.toString();
    if (endDate != null) map['endDate'] = endDate.toString();
    if (excludeCancelled != null) {
      map['excludeCancelled'] = excludeCancelled.toString();
    }
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
