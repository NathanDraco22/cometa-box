class InvoiceCancellationRequestQueryParams {
  final String? branchId;
  final String? status;
  final String? invoiceId;
  final String? requestedBy;
  final int? startDate;
  final int? endDate;
  final int? offset;
  final int? limit;

  const InvoiceCancellationRequestQueryParams({
    this.branchId,
    this.status,
    this.invoiceId,
    this.requestedBy,
    this.startDate,
    this.endDate,
    this.offset,
    this.limit,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (branchId != null) map['branchId'] = branchId!;
    if (status != null) map['status'] = status!;
    if (invoiceId != null) map['invoiceId'] = invoiceId!;
    if (requestedBy != null) map['requestedBy'] = requestedBy!;
    if (startDate != null) map['startDate'] = startDate.toString();
    if (endDate != null) map['endDate'] = endDate.toString();
    if (offset != null) map['offset'] = offset.toString();
    if (limit != null) map['limit'] = limit.toString();
    return map;
  }
}
