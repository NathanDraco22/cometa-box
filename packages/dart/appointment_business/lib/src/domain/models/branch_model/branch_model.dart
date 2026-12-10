/// Campos comunes de una sucursal.
class BaseBranch {
  const BaseBranch({
    required this.name,
    this.idCard = '',
    this.address = '',
    this.email = '',
    this.phone = '',
    this.description = '',
    this.imageUrl,
    this.isActive = true,
  });

  final String name;
  final String idCard;
  final String address;
  final String email;
  final String phone;
  final String description;
  final String? imageUrl;
  final bool isActive;

  Map<String, dynamic> toJson() => {
    'name': name,
    'idCard': idCard,
    'address': address,
    'email': email,
    'phone': phone,
    'description': description,
    'imageUrl': imageUrl,
    'isActive': isActive,
  };
}

/// Payload de creación de una sucursal.
class CreateBranch extends BaseBranch {
  const CreateBranch({
    required super.name,
    super.idCard,
    super.address,
    super.email,
    super.phone,
    super.description,
    super.imageUrl,
    super.isActive,
  });
}

/// Payload de actualización parcial de una sucursal.
class UpdateBranch {
  const UpdateBranch({
    this.name,
    this.idCard,
    this.address,
    this.email,
    this.phone,
    this.description,
    this.imageUrl,
    this.isActive,
  });

  final String? name;
  final String? idCard;
  final String? address;
  final String? email;
  final String? phone;
  final String? description;
  final String? imageUrl;
  final bool? isActive;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (name != null) map['name'] = name;
    if (idCard != null) map['idCard'] = idCard;
    if (address != null) map['address'] = address;
    if (email != null) map['email'] = email;
    if (phone != null) map['phone'] = phone;
    if (description != null) map['description'] = description;
    if (imageUrl != null) map['imageUrl'] = imageUrl;
    if (isActive != null) map['isActive'] = isActive;
    return map;
  }
}

/// Sucursal tal como la devuelve el servidor.
class BranchInDb extends BaseBranch {
  const BranchInDb({
    required this.id,
    required super.name,
    super.idCard,
    super.address,
    super.email,
    super.phone,
    super.description,
    super.imageUrl,
    super.isActive,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  factory BranchInDb.fromJson(Map<String, dynamic> json) {
    return BranchInDb(
      id: json['id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      idCard: json['idCard'] as String? ?? '',
      address: json['address'] as String? ?? '',
      email: json['email'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      description: json['description'] as String? ?? '',
      imageUrl: json['imageUrl'] as String?,
      isActive: json['isActive'] as bool? ?? true,
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.whereType<String>()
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
