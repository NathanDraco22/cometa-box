import '../common/common.dart';

/// Tipo de movimiento de caja.
///
/// `in` es una palabra reservada en Dart, por eso los valores del enum usan
/// `cashIn`/`cashOut` y el contrato JSON viaja en [apiValue].
enum CashMovementType {
  cashIn('in'),
  cashOut('out');

  const CashMovementType(this.apiValue);

  /// Valor que viaja en el contrato JSON.
  final String apiValue;

  /// Normaliza un valor del contrato; cualquier valor desconocido cae en
  /// [fallback].
  static CashMovementType fromJson(
    String? value, {
    CashMovementType fallback = CashMovementType.cashIn,
  }) {
    if (value == null) return fallback;

    final normalized = value.trim().toLowerCase().replaceAll('_', '');
    for (final type in CashMovementType.values) {
      if (type.apiValue.toLowerCase().replaceAll('_', '') == normalized ||
          type.name.toLowerCase() == normalized) {
        return type;
      }
    }
    return fallback;
  }
}

/// Campos comunes de un movimiento de caja.
///
/// Los importes están en centavos. `createdBy` lo inyecta el servidor.
class BaseCashMovement {
  const BaseCashMovement({
    this.branchId = 'ORIGIN_BRANCH',
    this.docNumber = '',
    this.type = CashMovementType.cashIn,
    this.amount = 0,
    this.reason = '',
    this.createdBy = const UserInfo(),
  });

  final String branchId;
  final String docNumber;
  final CashMovementType type;
  final int amount;
  final String reason;
  final UserInfo createdBy;

  Map<String, dynamic> toJson() => {
    'branchId': branchId,
    'docNumber': docNumber,
    'type': type.apiValue,
    'amount': amount,
    'reason': reason,
    'createdBy': createdBy.toJson(),
  };
}

/// Payload de creación; no envía `docNumber` ni `createdBy`, que resuelve el
/// servidor.
class CreateCashMovement extends BaseCashMovement {
  const CreateCashMovement({
    super.branchId,
    super.type,
    super.amount,
    super.reason,
  });

  @override
  Map<String, dynamic> toJson() => {
    'branchId': branchId,
    'type': type.apiValue,
    'amount': amount,
    'reason': reason,
  };
}

/// Payload de actualización. Solo la razón es mutable; el monto y el tipo son
/// inmutables.
class UpdateCashMovement {
  const UpdateCashMovement({this.reason});

  final String? reason;

  Map<String, dynamic> toJson() => {if (reason != null) 'reason': reason};
}

/// Movimiento de caja tal como lo devuelve el servidor.
class CashMovementInDb extends BaseCashMovement {
  const CashMovementInDb({
    required this.id,
    super.branchId,
    super.docNumber,
    super.type,
    super.amount,
    super.reason,
    super.createdBy,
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

  factory CashMovementInDb.fromJson(Map<String, dynamic> json) {
    final rawCreatedBy = json['createdBy'];

    return CashMovementInDb(
      id: json['id'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      docNumber: json['docNumber'] as String? ?? '',
      type: CashMovementType.fromJson(json['type'] as String?),
      amount: (json['amount'] as num?)?.toInt() ?? 0,
      reason: json['reason'] as String? ?? '',
      createdBy: rawCreatedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCreatedBy))
          : const UserInfo(),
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

  CashMovementInDb copyWith({
    String? id,
    String? branchId,
    String? docNumber,
    CashMovementType? type,
    int? amount,
    String? reason,
    UserInfo? createdBy,
    List<String>? searchPrefixes,
    int? createdAt,
    int? updatedAt,
    bool? isDeleted,
    int? deletedAt,
  }) {
    return CashMovementInDb(
      id: id ?? this.id,
      branchId: branchId ?? this.branchId,
      docNumber: docNumber ?? this.docNumber,
      type: type ?? this.type,
      amount: amount ?? this.amount,
      reason: reason ?? this.reason,
      createdBy: createdBy ?? this.createdBy,
      searchPrefixes: searchPrefixes ?? this.searchPrefixes,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      isDeleted: isDeleted ?? this.isDeleted,
      deletedAt: deletedAt ?? this.deletedAt,
    );
  }
}

/// Totales de caja en un rango (importes en centavos).
class CashMovementTotals {
  const CashMovementTotals({
    this.totalIn = 0,
    this.totalOut = 0,
    this.netBalance = 0,
    this.countIn = 0,
    this.countOut = 0,
    this.count = 0,
  });

  final int totalIn;
  final int totalOut;
  final int netBalance;
  final int countIn;
  final int countOut;
  final int count;

  factory CashMovementTotals.fromJson(Map<String, dynamic> json) {
    return CashMovementTotals(
      totalIn: (json['totalIn'] as num?)?.toInt() ?? 0,
      totalOut: (json['totalOut'] as num?)?.toInt() ?? 0,
      netBalance: (json['netBalance'] as num?)?.toInt() ?? 0,
      countIn: (json['countIn'] as num?)?.toInt() ?? 0,
      countOut: (json['countOut'] as num?)?.toInt() ?? 0,
      count: (json['count'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'totalIn': totalIn,
    'totalOut': totalOut,
    'netBalance': netBalance,
    'countIn': countIn,
    'countOut': countOut,
    'count': count,
  };
}
