class InvoiceQueryParams {
  final String? status;
  final String? financialStatus;
  final String? branchId;
  final String? clientId;
  final String? appointmentId;
  final String? paymentType;
  final int? startDate;
  final int? endDate;
  final bool? byPaidAt;
  final bool? excludeCancelled;
  final int? limit;
  final int? offset;

  const InvoiceQueryParams({
    this.status,
    this.financialStatus,
    this.branchId,
    this.clientId,
    this.appointmentId,
    this.paymentType,
    this.startDate,
    this.endDate,
    this.byPaidAt,
    this.excludeCancelled,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (status != null) map['status'] = status!;
    if (financialStatus != null) map['financialStatus'] = financialStatus!;
    if (branchId != null) map['branchId'] = branchId!;
    if (clientId != null) map['clientId'] = clientId!;
    if (appointmentId != null) map['appointmentId'] = appointmentId!;
    if (paymentType != null) map['paymentType'] = paymentType!;
    if (startDate != null) map['startDate'] = startDate.toString();
    if (endDate != null) map['endDate'] = endDate.toString();
    if (byPaidAt != null) map['byPaidAt'] = byPaidAt.toString();
    if (excludeCancelled != null) {
      map['excludeCancelled'] = excludeCancelled.toString();
    }
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
