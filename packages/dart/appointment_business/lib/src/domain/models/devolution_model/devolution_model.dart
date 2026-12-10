import '../common/common.dart';

/// Estados del flujo de una devolución directa.
abstract final class DevolutionStatus {
  static const String pending = 'pending';
  static const String completed = 'completed';
  static const String cancelled = 'cancelled';

  static const List<String> values = [pending, completed, cancelled];
}

/// Campos comunes de una devolución (importes en centavos).
class BaseDevolution {
  const BaseDevolution({
    required this.clientId,
    required this.originalInvoiceId,
    this.branchId = 'ORIGIN_BRANCH',
    this.returnedItems = const [],
    this.description = '',
    this.status = DevolutionStatus.pending,
    this.totalCost = 0,
    this.total = 0,
  });

  final String clientId;
  final String originalInvoiceId;
  final String branchId;
  final List<SaleItem> returnedItems;
  final String description;
  final String status;
  final int totalCost;
  final int total;

  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'originalInvoiceId': originalInvoiceId,
    'branchId': branchId,
    'returnedItems': returnedItems.map((item) => item.toJson()).toList(),
    'description': description,
    'status': status,
    'totalCost': totalCost,
    'total': total,
  };
}

/// Payload de creación; los totales y el `docNumber` los calcula el servidor.
class CreateDevolution extends BaseDevolution {
  const CreateDevolution({
    required super.clientId,
    required super.originalInvoiceId,
    super.branchId,
    super.returnedItems,
    super.description,
    super.status,
  });

  @override
  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'originalInvoiceId': originalInvoiceId,
    'branchId': branchId,
    'returnedItems': returnedItems.map((item) => item.toJson()).toList(),
    'description': description,
    'status': status,
  };
}

/// Actualización parcial de una devolución.
///
/// El `PATCH` del backend solo acepta `returnedItems` y `description`; los
/// cambios de estado se hacen con `/complete` y `/cancel`.
class UpdateDevolution {
  const UpdateDevolution({this.returnedItems, this.description});

  final List<SaleItem>? returnedItems;
  final String? description;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (returnedItems != null) {
      map['returnedItems'] = returnedItems!
          .map((item) => item.toJson())
          .toList();
    }
    if (description != null) map['description'] = description;
    return map;
  }
}

/// Devolución tal como la devuelve el servidor.
class DevolutionInDb extends BaseDevolution {
  const DevolutionInDb({
    required this.id,
    required super.clientId,
    required super.originalInvoiceId,
    super.branchId,
    this.docNumber = '',
    this.clientInfo = const ClientInfo(),
    this.originalInvoiceDocNumber = '',
    super.returnedItems,
    super.description,
    super.status,
    super.totalCost,
    super.total,
    this.createdBy = const UserInfo(),
    this.completedAt,
    this.completedBy,
    this.cancelledAt,
    this.cancelledBy,
    this.cancellationReason,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final String docNumber;
  final ClientInfo clientInfo;
  final String originalInvoiceDocNumber;
  final UserInfo createdBy;
  final int? completedAt;
  final UserInfo? completedBy;
  final int? cancelledAt;
  final UserInfo? cancelledBy;
  final String? cancellationReason;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  bool get isCancelled =>
      status == DevolutionStatus.cancelled || cancelledAt != null;

  factory DevolutionInDb.fromJson(Map<String, dynamic> json) {
    final rawClientInfo = json['clientInfo'];
    final rawCreatedBy = json['createdBy'];
    final rawCompletedBy = json['completedBy'];
    final rawCancelledBy = json['cancelledBy'];

    return DevolutionInDb(
      id: json['id'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      clientId: json['clientId'] as String? ?? '',
      clientInfo: rawClientInfo is Map
          ? ClientInfo.fromJson(Map<String, dynamic>.from(rawClientInfo))
          : const ClientInfo(),
      originalInvoiceId: json['originalInvoiceId'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      originalInvoiceDocNumber:
          json['originalInvoiceDocNumber'] as String? ?? '',
      returnedItems:
          (json['returnedItems'] as List<dynamic>?)
              ?.whereType<Map>()
              .map((item) => SaleItem.fromJson(Map<String, dynamic>.from(item)))
              .toList() ??
          const [],
      description: json['description'] as String? ?? '',
      status: json['status'] as String? ?? DevolutionStatus.pending,
      totalCost: (json['totalCost'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      createdBy: rawCreatedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCreatedBy))
          : const UserInfo(),
      completedAt: (json['completedAt'] as num?)?.toInt(),
      completedBy: rawCompletedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCompletedBy))
          : null,
      cancelledAt: (json['cancelledAt'] as num?)?.toInt(),
      cancelledBy: rawCancelledBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCancelledBy))
          : null,
      cancellationReason: json['cancellationReason'] as String?,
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
    'docNumber': docNumber,
    'clientInfo': clientInfo.toJson(),
    'originalInvoiceDocNumber': originalInvoiceDocNumber,
    'createdBy': createdBy.toJson(),
    'completedAt': completedAt,
    'completedBy': completedBy?.toJson(),
    'cancelledAt': cancelledAt,
    'cancelledBy': cancelledBy?.toJson(),
    'cancellationReason': cancellationReason,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
