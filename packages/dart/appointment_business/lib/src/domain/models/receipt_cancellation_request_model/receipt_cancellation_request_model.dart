import '../common/common.dart';
import '../invoice_cancellation_request_model/invoice_cancellation_request_model.dart';

/// Campos comunes de una solicitud de anulación de recibo.
class BaseReceiptCancellationRequest {
  const BaseReceiptCancellationRequest({
    this.docNumber = '',
    this.branchId = 'ORIGIN_BRANCH',
    required this.receiptId,
    this.receiptDocNumber = '',
    this.receiptTotal = 0,
    this.receiptPaymentMethod = PaymentMethod.cash,
    this.clientId = '',
    this.clientInfo = const ClientInfo(),
    required this.reason,
    this.requestedBy = const UserInfo(),
  });

  final String docNumber;
  final String branchId;
  final String receiptId;
  final String receiptDocNumber;
  final int receiptTotal;
  final String receiptPaymentMethod;
  final String clientId;
  final ClientInfo clientInfo;
  final String reason;
  final UserInfo requestedBy;

  Map<String, dynamic> toJson() => {
    'docNumber': docNumber,
    'branchId': branchId,
    'receiptId': receiptId,
    'receiptDocNumber': receiptDocNumber,
    'receiptTotal': receiptTotal,
    'receiptPaymentMethod': receiptPaymentMethod,
    'clientId': clientId,
    'clientInfo': clientInfo.toJson(),
    'reason': reason,
    'requestedBy': requestedBy.toJson(),
  };
}

/// Payload de creación de una solicitud de anulación de recibo.
class CreateReceiptCancellationRequest {
  const CreateReceiptCancellationRequest({
    required this.receiptId,
    required this.reason,
    this.requestedBy,
  });

  final String receiptId;
  final String reason;
  final UserInfo? requestedBy;

  Map<String, dynamic> toJson() => {
    'receiptId': receiptId,
    'reason': reason,
    if (requestedBy != null) 'requestedBy': requestedBy!.toJson(),
  };
}

/// Solicitud de anulación de recibo tal como la devuelve el servidor.
class ReceiptCancellationRequestInDb extends BaseReceiptCancellationRequest {
  const ReceiptCancellationRequestInDb({
    required this.id,
    super.docNumber,
    super.branchId,
    required super.receiptId,
    super.receiptDocNumber,
    super.receiptTotal,
    super.receiptPaymentMethod,
    super.clientId,
    super.clientInfo,
    required super.reason,
    super.requestedBy,
    this.status = CancellationRequestStatus.pending,
    this.reviewedBy,
    this.reviewedAt,
    this.reviewNotes,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final String status;
  final UserInfo? reviewedBy;
  final int? reviewedAt;
  final String? reviewNotes;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  bool get isPending => status == CancellationRequestStatus.pending;

  factory ReceiptCancellationRequestInDb.fromJson(Map<String, dynamic> json) {
    final rawClientInfo = json['clientInfo'];
    final rawRequestedBy = json['requestedBy'];
    final rawReviewedBy = json['reviewedBy'];

    return ReceiptCancellationRequestInDb(
      id: json['id'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      receiptId: json['receiptId'] as String? ?? '',
      receiptDocNumber: json['receiptDocNumber'] as String? ?? '',
      receiptTotal: (json['receiptTotal'] as num?)?.toInt() ?? 0,
      receiptPaymentMethod:
          json['receiptPaymentMethod'] as String? ?? PaymentMethod.cash,
      clientId: json['clientId'] as String? ?? '',
      clientInfo: rawClientInfo is Map
          ? ClientInfo.fromJson(Map<String, dynamic>.from(rawClientInfo))
          : const ClientInfo(),
      reason: json['reason'] as String? ?? '',
      requestedBy: rawRequestedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawRequestedBy))
          : const UserInfo(),
      status: json['status'] as String? ?? CancellationRequestStatus.pending,
      reviewedBy: rawReviewedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawReviewedBy))
          : null,
      reviewedAt: (json['reviewedAt'] as num?)?.toInt(),
      reviewNotes: json['reviewNotes'] as String?,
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
    'status': status,
    'reviewedBy': reviewedBy?.toJson(),
    'reviewedAt': reviewedAt,
    'reviewNotes': reviewNotes,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
