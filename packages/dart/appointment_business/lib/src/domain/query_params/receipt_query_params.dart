class ReceiptQueryParams {
  final String? clientId;
  final String? branchId;
  final String? paymentMethod;
  final bool? isMixedPayment;
  final int? startDate;
  final int? endDate;
  final bool? excludeCancelled;
  final int? limit;
  final int? offset;

  const ReceiptQueryParams({
    this.clientId,
    this.branchId,
    this.paymentMethod,
    this.isMixedPayment,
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
    if (paymentMethod != null) map['paymentMethod'] = paymentMethod!;
    if (isMixedPayment != null) {
      map['isMixedPayment'] = isMixedPayment.toString();
    }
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
