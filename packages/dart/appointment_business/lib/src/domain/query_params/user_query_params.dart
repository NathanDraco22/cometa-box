class UserQueryParams {
  final String? search;
  final String? defaultBranchId;
  final int? limit;
  final int? offset;

  const UserQueryParams({
    this.search,
    this.defaultBranchId,
    this.limit,
    this.offset,
  });

  Map<String, String> toMap() {
    final map = <String, String>{};
    if (search != null) map['search'] = search!;
    if (defaultBranchId != null) map['defaultBranchId'] = defaultBranchId!;
    if (limit != null) map['limit'] = limit.toString();
    if (offset != null) map['offset'] = offset.toString();
    return map;
  }
}
