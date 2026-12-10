/// Campos comunes de una cuenta bancaria del tenant.
class BaseBankAccount {
  const BaseBankAccount({
    required this.bankCode,
    required this.bankName,
    required this.accountName,
    required this.holderName,
    this.countryCode = '',
    this.accountNumber = '',
    this.isActive = true,
  });

  final String bankCode;
  final String bankName;
  final String countryCode;
  final String accountName;
  final String holderName;
  final String accountNumber;
  final bool isActive;

  Map<String, dynamic> toJson() => {
    'bankCode': bankCode,
    'bankName': bankName,
    'countryCode': countryCode,
    'accountName': accountName,
    'holderName': holderName,
    'accountNumber': accountNumber,
    'isActive': isActive,
  };
}

/// Payload de creación de una cuenta bancaria.
class CreateBankAccount extends BaseBankAccount {
  const CreateBankAccount({
    required super.bankCode,
    required super.bankName,
    required super.accountName,
    required super.holderName,
    super.countryCode,
    super.accountNumber,
    super.isActive,
  });
}

/// Payload de actualización parcial de una cuenta bancaria.
class UpdateBankAccount {
  const UpdateBankAccount({
    this.bankCode,
    this.bankName,
    this.countryCode,
    this.accountName,
    this.holderName,
    this.accountNumber,
    this.isActive,
  });

  final String? bankCode;
  final String? bankName;
  final String? countryCode;
  final String? accountName;
  final String? holderName;
  final String? accountNumber;
  final bool? isActive;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (bankCode != null) map['bankCode'] = bankCode;
    if (bankName != null) map['bankName'] = bankName;
    if (countryCode != null) map['countryCode'] = countryCode;
    if (accountName != null) map['accountName'] = accountName;
    if (holderName != null) map['holderName'] = holderName;
    if (accountNumber != null) map['accountNumber'] = accountNumber;
    if (isActive != null) map['isActive'] = isActive;
    return map;
  }
}

/// Cuenta bancaria tal como la devuelve el servidor.
class BankAccountInDb extends BaseBankAccount {
  const BankAccountInDb({
    required this.id,
    required super.bankCode,
    required super.bankName,
    required super.accountName,
    required super.holderName,
    super.countryCode,
    super.accountNumber,
    super.isActive,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
    this.deletedAt,
  });

  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;
  final int? deletedAt;

  factory BankAccountInDb.fromJson(Map<String, dynamic> json) {
    return BankAccountInDb(
      id: json['id'] as String? ?? '',
      bankCode: json['bankCode'] as String? ?? '',
      bankName: json['bankName'] as String? ?? '',
      countryCode: json['countryCode'] as String? ?? '',
      accountName: json['accountName'] as String? ?? '',
      holderName: json['holderName'] as String? ?? '',
      accountNumber: json['accountNumber'] as String? ?? '',
      isActive: json['isActive'] as bool? ?? true,
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.whereType<String>()
              .toList() ??
          const [],
      createdAt: (json['createdAt'] as num?)?.toInt() ?? 0,
      updatedAt: (json['updatedAt'] as num?)?.toInt(),
      isDeleted: json['isDeleted'] as bool? ?? false,
      deletedAt: (json['deletedAt'] as num?)?.toInt(),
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
    'deletedAt': deletedAt,
  };

  BankAccountInDb copyWith({
    String? id,
    String? bankCode,
    String? bankName,
    String? countryCode,
    String? accountName,
    String? holderName,
    String? accountNumber,
    bool? isActive,
    List<String>? searchPrefixes,
    int? createdAt,
    int? updatedAt,
    bool? isDeleted,
    int? deletedAt,
  }) {
    return BankAccountInDb(
      id: id ?? this.id,
      bankCode: bankCode ?? this.bankCode,
      bankName: bankName ?? this.bankName,
      countryCode: countryCode ?? this.countryCode,
      accountName: accountName ?? this.accountName,
      holderName: holderName ?? this.holderName,
      accountNumber: accountNumber ?? this.accountNumber,
      isActive: isActive ?? this.isActive,
      searchPrefixes: searchPrefixes ?? this.searchPrefixes,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      isDeleted: isDeleted ?? this.isDeleted,
      deletedAt: deletedAt ?? this.deletedAt,
    );
  }
}
