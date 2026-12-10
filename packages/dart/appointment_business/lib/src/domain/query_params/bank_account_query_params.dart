class BankAccountQueryParams {
  final bool? onlyActive;
  final int? limit;
  final int? offset;

  const BankAccountQueryParams({this.onlyActive, this.limit, this.offset});

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (onlyActive != null) map['onlyActive'] = onlyActive.toString();
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
