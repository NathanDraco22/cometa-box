class ClientQueryParams {
  final String? search;
  final int? limit;
  final int? offset;

  const ClientQueryParams({this.search, this.limit, this.offset});

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (search != null) map['search'] = search!;
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
