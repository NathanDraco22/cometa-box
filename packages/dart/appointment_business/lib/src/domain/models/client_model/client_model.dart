class BaseClient {
  final String fullName;
  final String phone;
  final String? email;
  final String? notes;

  const BaseClient({
    required this.fullName,
    required this.phone,
    this.email,
    this.notes,
  });

  Map<String, dynamic> toJson() => {
    'fullName': fullName,
    'phone': phone,
    'email': email,
    'notes': notes,
  };
}

class CreateClient extends BaseClient {
  const CreateClient({
    required super.fullName,
    required super.phone,
    super.email,
    super.notes,
  });
}

class UpdateClient {
  final String? fullName;
  final String? phone;
  final String? email;
  final String? notes;

  const UpdateClient({this.fullName, this.phone, this.email, this.notes});

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (fullName != null) map['fullName'] = fullName;
    if (phone != null) map['phone'] = phone;
    if (email != null) map['email'] = email;
    if (notes != null) map['notes'] = notes;
    return map;
  }
}

class ClientInDb extends BaseClient {
  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  const ClientInDb({
    required this.id,
    required super.fullName,
    required super.phone,
    required this.createdAt,
    super.email,
    super.notes,
    this.searchPrefixes = const [],
    this.updatedAt,
    this.isDeleted = false,
  });

  factory ClientInDb.fromJson(Map<String, dynamic> json) {
    return ClientInDb(
      id: json['id'] as String,
      fullName: json['fullName'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      email: json['email'] as String?,
      notes: json['notes'] as String?,
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.map((item) => item as String)
              .toList() ??
          const [],
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
      isDeleted: json['isDeleted'] as bool? ?? false,
    );
  }

  @override
  Map<String, dynamic> toJson() => {
    ...super.toJson(),
    'id': id,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
