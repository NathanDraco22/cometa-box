import '../common/common.dart';
import '../invoice_model/invoice_model.dart';

/// Estado de una solicitud de anulación.
abstract final class CancellationRequestStatus {
  static const String pending = 'pending';
  static const String approved = 'approved';
  static const String rejected = 'rejected';
  static const String cancelled = 'cancelled';

  static const List<String> values = [pending, approved, rejected, cancelled];
}

/// Campos comunes de una solicitud de anulación de factura.
class BaseInvoiceCancellationRequest {
  const BaseInvoiceCancellationRequest({
    this.docNumber = '',
    this.branchId = 'ORIGIN_BRANCH',
    required this.invoiceId,
    this.invoiceDocNumber = '',
    this.invoiceTotal = 0,
    this.invoicePaymentType = PaymentType.cash,
    this.invoiceStatus = InvoiceStatus.completed,
    this.clientId = '',
    this.clientInfo = const ClientInfo(),
    required this.reason,
    this.requestedBy = const UserInfo(),
  });

  final String docNumber;
  final String branchId;
  final String invoiceId;
  final String invoiceDocNumber;
  final int invoiceTotal;
  final String invoicePaymentType;
  final String invoiceStatus;
  final String clientId;
  final ClientInfo clientInfo;
  final String reason;
  final UserInfo requestedBy;

  Map<String, dynamic> toJson() => {
    'docNumber': docNumber,
    'branchId': branchId,
    'invoiceId': invoiceId,
    'invoiceDocNumber': invoiceDocNumber,
    'invoiceTotal': invoiceTotal,
    'invoicePaymentType': invoicePaymentType,
    'invoiceStatus': invoiceStatus,
    'clientId': clientId,
    'clientInfo': clientInfo.toJson(),
    'reason': reason,
    'requestedBy': requestedBy.toJson(),
  };
}

/// Payload de creación de una solicitud de anulación de factura.
class CreateInvoiceCancellationRequest {
  const CreateInvoiceCancellationRequest({
    required this.invoiceId,
    required this.reason,
    this.requestedBy,
  });

  final String invoiceId;
  final String reason;
  final UserInfo? requestedBy;

  Map<String, dynamic> toJson() => {
    'invoiceId': invoiceId,
    'reason': reason,
    if (requestedBy != null) 'requestedBy': requestedBy!.toJson(),
  };
}

/// Payload para aprobar una solicitud de anulación.
class ApproveCancellationRequestBody {
  const ApproveCancellationRequestBody({this.reviewNotes = ''});

  final String reviewNotes;

  Map<String, dynamic> toJson() => {'reviewNotes': reviewNotes};
}

/// Payload para rechazar una solicitud de anulación.
class RejectCancellationRequestBody {
  const RejectCancellationRequestBody({required this.reviewNotes});

  final String reviewNotes;

  Map<String, dynamic> toJson() => {'reviewNotes': reviewNotes};
}

/// Solicitud de anulación de factura tal como la devuelve el servidor.
class InvoiceCancellationRequestInDb extends BaseInvoiceCancellationRequest {
  const InvoiceCancellationRequestInDb({
    required this.id,
    super.docNumber,
    super.branchId,
    required super.invoiceId,
    super.invoiceDocNumber,
    super.invoiceTotal,
    super.invoicePaymentType,
    super.invoiceStatus,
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

  factory InvoiceCancellationRequestInDb.fromJson(Map<String, dynamic> json) {
    final rawClientInfo = json['clientInfo'];
    final rawRequestedBy = json['requestedBy'];
    final rawReviewedBy = json['reviewedBy'];

    return InvoiceCancellationRequestInDb(
      id: json['id'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      invoiceId: json['invoiceId'] as String? ?? '',
      invoiceDocNumber: json['invoiceDocNumber'] as String? ?? '',
      invoiceTotal: (json['invoiceTotal'] as num?)?.toInt() ?? 0,
      invoicePaymentType:
          json['invoicePaymentType'] as String? ?? PaymentType.cash,
      invoiceStatus:
          json['invoiceStatus'] as String? ?? InvoiceStatus.completed,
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
