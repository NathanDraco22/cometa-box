import '../common/common.dart';

/// Factura sobre la que se aplica un recibo y el monto aplicado (centavos).
class AppliedInvoice {
  const AppliedInvoice({
    required this.invoiceId,
    this.docNumber = '',
    this.amountApplied = 0,
  });

  final String invoiceId;
  final String docNumber;
  final int amountApplied;

  factory AppliedInvoice.fromJson(Map<String, dynamic> json) {
    return AppliedInvoice(
      invoiceId: json['invoiceId'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      amountApplied: (json['amountApplied'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'invoiceId': invoiceId,
    'docNumber': docNumber,
    'amountApplied': amountApplied,
  };
}

/// Campos comunes de un recibo de cobro/abono.
///
/// Los importes están en centavos. `paymentDetail` solo aplica a pagos en
/// efectivo.
class BaseReceipt {
  const BaseReceipt({
    required this.clientId,
    this.branchId = 'ORIGIN_BRANCH',
    this.clientInfo = const ClientInfo(),
    this.appliedInvoices = const [],
    this.paymentMethod = PaymentMethod.cash,
    this.bankReference = '',
    this.bankAccountId,
    this.paymentDetail,
    this.total = 0,
    this.isMixedPayment = false,
  });

  final String clientId;
  final String branchId;
  final ClientInfo clientInfo;
  final List<AppliedInvoice> appliedInvoices;
  final String paymentMethod;
  final String bankReference;
  final String? bankAccountId;
  final PaymentDetail? paymentDetail;
  final int total;

  /// `true` cuando el recibo lo genera automáticamente un pago combinado.
  final bool isMixedPayment;

  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'branchId': branchId,
    'clientInfo': clientInfo.toJson(),
    'appliedInvoices': appliedInvoices.map((item) => item.toJson()).toList(),
    'paymentMethod': paymentMethod,
    'bankReference': bankReference,
    'bankAccountId': bankAccountId,
    'paymentDetail': paymentDetail?.toJson(),
    'total': total,
    'isMixedPayment': isMixedPayment,
  };
}

/// Payload de creación; no envía `clientInfo` ni `isMixedPayment`, que resuelve
/// el servidor.
class CreateReceipt extends BaseReceipt {
  const CreateReceipt({
    required super.clientId,
    super.branchId,
    super.appliedInvoices,
    super.paymentMethod,
    super.bankReference,
    super.bankAccountId,
    super.paymentDetail,
    super.total,
  });

  @override
  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'branchId': branchId,
    'appliedInvoices': appliedInvoices.map((item) => item.toJson()).toList(),
    'paymentMethod': paymentMethod,
    'bankReference': bankReference,
    'bankAccountId': bankAccountId,
    'paymentDetail': paymentDetail?.toJson(),
    'total': total,
  };
}

/// Recibo tal como lo devuelve el servidor.
class ReceiptInDb extends BaseReceipt {
  const ReceiptInDb({
    required this.id,
    required super.clientId,
    super.branchId,
    this.docNumber = '',
    super.clientInfo,
    super.appliedInvoices,
    super.paymentMethod,
    super.bankReference,
    super.bankAccountId,
    this.bankAccountSnapshot,
    super.paymentDetail,
    super.total,
    super.isMixedPayment,
    this.createdBy = const UserInfo(),
    this.cancelledAt,
    this.cancelledBy,
    this.cancellationReason,
    this.cancellationRequestId,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
    this.deletedAt,
  });

  final String id;
  final String docNumber;
  final BankAccountSnapshot? bankAccountSnapshot;
  final UserInfo createdBy;
  final int? cancelledAt;
  final UserInfo? cancelledBy;
  final String? cancellationReason;
  final String? cancellationRequestId;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;
  final int? deletedAt;

  bool get isCancelled => cancelledAt != null || isDeleted;

  factory ReceiptInDb.fromJson(Map<String, dynamic> json) {
    final rawClientInfo = json['clientInfo'];
    final rawPaymentDetail = json['paymentDetail'];
    final rawCreatedBy = json['createdBy'];
    final rawCancelledBy = json['cancelledBy'];
    final rawBankAccountSnapshot = json['bankAccountSnapshot'];

    return ReceiptInDb(
      id: json['id'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      clientId: json['clientId'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      clientInfo: rawClientInfo is Map
          ? ClientInfo.fromJson(Map<String, dynamic>.from(rawClientInfo))
          : const ClientInfo(),
      appliedInvoices:
          (json['appliedInvoices'] as List<dynamic>?)
              ?.whereType<Map>()
              .map(
                (item) =>
                    AppliedInvoice.fromJson(Map<String, dynamic>.from(item)),
              )
              .toList() ??
          const [],
      paymentMethod: json['paymentMethod'] as String? ?? PaymentMethod.cash,
      bankReference: json['bankReference'] as String? ?? '',
      bankAccountId: json['bankAccountId'] as String?,
      bankAccountSnapshot: rawBankAccountSnapshot is Map
          ? BankAccountSnapshot.fromJson(
              Map<String, dynamic>.from(rawBankAccountSnapshot),
            )
          : null,
      paymentDetail: rawPaymentDetail is Map
          ? PaymentDetail.fromJson(Map<String, dynamic>.from(rawPaymentDetail))
          : null,
      total: (json['total'] as num?)?.toInt() ?? 0,
      isMixedPayment: json['isMixedPayment'] as bool? ?? false,
      createdBy: rawCreatedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCreatedBy))
          : const UserInfo(),
      cancelledAt: (json['cancelledAt'] as num?)?.toInt(),
      cancelledBy: rawCancelledBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCancelledBy))
          : null,
      cancellationReason: json['cancellationReason'] as String?,
      cancellationRequestId: json['cancellationRequestId'] as String?,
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
    'docNumber': docNumber,
    'bankAccountSnapshot': bankAccountSnapshot?.toJson(),
    'createdBy': createdBy.toJson(),
    'cancelledAt': cancelledAt,
    'cancelledBy': cancelledBy?.toJson(),
    'cancellationReason': cancellationReason,
    'cancellationRequestId': cancellationRequestId,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
    'deletedAt': deletedAt,
  };
}

/// Total recaudado en un rango.
class ReceiptTotals {
  const ReceiptTotals({this.count = 0, this.total = 0});

  final int count;
  final int total;

  factory ReceiptTotals.fromJson(Map<String, dynamic> json) {
    return ReceiptTotals(
      count: (json['count'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {'count': count, 'total': total};
}

/// Total recaudado agrupado por método de pago.
class ReceiptPaymentMethodTotal {
  const ReceiptPaymentMethodTotal({
    this.paymentMethod = PaymentMethod.cash,
    this.count = 0,
    this.total = 0,
  });

  final String paymentMethod;
  final int count;
  final int total;

  factory ReceiptPaymentMethodTotal.fromJson(Map<String, dynamic> json) {
    return ReceiptPaymentMethodTotal(
      paymentMethod: json['paymentMethod'] as String? ?? PaymentMethod.cash,
      count: (json['count'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
    'paymentMethod': paymentMethod,
    'count': count,
    'total': total,
  };
}
