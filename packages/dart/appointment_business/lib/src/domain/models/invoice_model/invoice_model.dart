import '../common/common.dart';

export 'invoice_totals_model.dart';

/// Estado operativo de una factura.
abstract final class InvoiceStatus {
  static const String draft = 'draft';
  static const String completed = 'completed';
  static const String cancelled = 'cancelled';

  static const List<String> values = [draft, completed, cancelled];
}

/// Estado financiero independiente del estado operativo.
abstract final class FinancialStatus {
  static const String pending = 'pending';
  static const String paid = 'paid';
  static const String partiallyPaid = 'partiallyPaid';

  static const List<String> values = [pending, paid, partiallyPaid];
}

/// Campos comunes de una factura (importes en centavos).
class BaseInvoice {
  const BaseInvoice({
    required this.clientId,
    this.branchId = 'ORIGIN_BRANCH',
    this.appointmentId,
    this.saleItems = const [],
    this.description = '',
    this.status = InvoiceStatus.draft,
    this.financialStatus = FinancialStatus.pending,
    this.paymentType = PaymentType.cash,
    this.bankReference = '',
    this.bankAccountId,
    this.paymentDetail,
    this.mixedPayments = const [],
    this.discountType,
    this.discountValue = 0,
    this.itemDiscounts = 0,
    this.invoiceDiscount = 0,
    this.subTotal = 0,
    this.totalIva = 0,
    this.totalCost = 0,
    this.total = 0,
    this.amountPaid = 0,
    this.paidAt,
    this.completedAt,
    this.cancelledAt,
    this.cancellationReason,
  });

  final String clientId;
  final String branchId;
  final String? appointmentId;
  final List<SaleItem> saleItems;
  final String description;
  final String status;
  final String financialStatus;
  final String paymentType;
  final String bankReference;
  final String? bankAccountId;
  final PaymentDetail? paymentDetail;
  final List<MixedPaymentPart> mixedPayments;
  final String? discountType;
  final int discountValue;
  final int itemDiscounts;
  final int invoiceDiscount;
  final int subTotal;
  final int totalIva;
  final int totalCost;
  final int total;
  final int amountPaid;
  final int? paidAt;
  final int? completedAt;
  final int? cancelledAt;
  final String? cancellationReason;

  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'branchId': branchId,
    'appointmentId': appointmentId,
    'saleItems': saleItems.map((item) => item.toJson()).toList(),
    'description': description,
    'status': status,
    'financialStatus': financialStatus,
    'paymentType': paymentType,
    'bankReference': bankReference,
    'bankAccountId': bankAccountId,
    'paymentDetail': paymentDetail?.toJson(),
    'mixedPayments': mixedPayments.map((part) => part.toJson()).toList(),
    'discountType': discountType,
    'discountValue': discountValue,
    'itemDiscounts': itemDiscounts,
    'invoiceDiscount': invoiceDiscount,
    'subTotal': subTotal,
    'totalIva': totalIva,
    'totalCost': totalCost,
    'total': total,
    'amountPaid': amountPaid,
    'paidAt': paidAt,
    'completedAt': completedAt,
    'cancelledAt': cancelledAt,
    'cancellationReason': cancellationReason,
  };
}

/// Payload de creación; no envía totales ni `docNumber`, que gestiona el
/// servidor.
class CreateInvoice extends BaseInvoice {
  const CreateInvoice({
    required super.clientId,
    super.branchId,
    super.appointmentId,
    super.saleItems,
    super.description,
    super.status,
    super.paymentType,
    super.bankReference,
    super.bankAccountId,
    super.paymentDetail,
    super.mixedPayments,
    super.discountType,
    super.discountValue,
  });

  @override
  Map<String, dynamic> toJson() => {
    'clientId': clientId,
    'branchId': branchId,
    'appointmentId': appointmentId,
    'saleItems': saleItems.map((item) => item.toJson()).toList(),
    'description': description,
    'status': status,
    'paymentType': paymentType,
    'bankReference': bankReference,
    'bankAccountId': bankAccountId,
    'paymentDetail': paymentDetail?.toJson(),
    'mixedPayments': mixedPayments.map((part) => part.toJson()).toList(),
    'discountType': discountType,
    'discountValue': discountValue,
  };
}

/// Actualización parcial de una factura; solo envía campos no nulos.
class UpdateInvoice {
  const UpdateInvoice({
    this.clientId,
    this.branchId,
    this.appointmentId,
    this.saleItems,
    this.description,
    this.paymentType,
    this.bankReference,
    this.bankAccountId,
    this.paymentDetail,
    this.mixedPayments,
    this.discountType,
    this.discountValue,
  });

  final String? clientId;
  final String? branchId;
  final String? appointmentId;
  final List<SaleItem>? saleItems;
  final String? description;
  final String? paymentType;
  final String? bankReference;
  final String? bankAccountId;
  final PaymentDetail? paymentDetail;
  final List<MixedPaymentPart>? mixedPayments;
  final String? discountType;
  final int? discountValue;

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (clientId != null) map['clientId'] = clientId;
    if (branchId != null) map['branchId'] = branchId;
    if (appointmentId != null) map['appointmentId'] = appointmentId;
    if (saleItems != null) {
      map['saleItems'] = saleItems!.map((item) => item.toJson()).toList();
    }
    if (description != null) map['description'] = description;
    if (paymentType != null) map['paymentType'] = paymentType;
    if (bankReference != null) map['bankReference'] = bankReference;
    if (bankAccountId != null) map['bankAccountId'] = bankAccountId;
    if (paymentDetail != null) {
      map['paymentDetail'] = paymentDetail!.toJson();
    }
    if (mixedPayments != null) {
      map['mixedPayments'] = mixedPayments!
          .map((part) => part.toJson())
          .toList();
    }
    if (discountType != null) map['discountType'] = discountType;
    if (discountValue != null) map['discountValue'] = discountValue;
    return map;
  }
}

/// Factura tal como la devuelve el servidor.
class InvoiceInDb extends BaseInvoice {
  const InvoiceInDb({
    required this.id,
    required super.clientId,
    super.branchId,
    this.docNumber = '',
    this.clientInfo = const ClientInfo(),
    super.appointmentId,
    super.saleItems,
    super.description,
    super.status,
    super.financialStatus,
    super.paymentType,
    super.bankReference,
    super.bankAccountId,
    this.bankAccountSnapshot,
    super.paymentDetail,
    super.mixedPayments,
    super.discountType,
    super.discountValue,
    super.itemDiscounts,
    super.invoiceDiscount,
    super.subTotal,
    super.totalIva,
    super.totalCost,
    super.total,
    super.amountPaid,
    super.paidAt,
    super.completedAt,
    super.cancelledAt,
    super.cancellationReason,
    this.createdBy = const UserInfo(),
    this.completedBy,
    this.cancelledBy,
    this.cancellationRequestId,
    this.searchPrefixes = const [],
    this.createdAt = 0,
    this.updatedAt,
    this.isDeleted = false,
  });

  final String id;
  final String docNumber;
  final ClientInfo clientInfo;
  final BankAccountSnapshot? bankAccountSnapshot;
  final UserInfo createdBy;
  final UserInfo? completedBy;
  final UserInfo? cancelledBy;
  final String? cancellationRequestId;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  int get totalDiscount => itemDiscounts + invoiceDiscount;

  int get totalRemaining => (total - amountPaid).clamp(0, 1 << 62);

  factory InvoiceInDb.fromJson(Map<String, dynamic> json) {
    final rawClientInfo = json['clientInfo'];
    final rawCreatedBy = json['createdBy'];
    final rawCompletedBy = json['completedBy'];
    final rawCancelledBy = json['cancelledBy'];
    final rawPaymentDetail = json['paymentDetail'];
    final rawBankAccountSnapshot = json['bankAccountSnapshot'];

    return InvoiceInDb(
      id: json['id'] as String? ?? '',
      docNumber: json['docNumber'] as String? ?? '',
      clientId: json['clientId'] as String? ?? '',
      branchId: json['branchId'] as String? ?? 'ORIGIN_BRANCH',
      clientInfo: rawClientInfo is Map
          ? ClientInfo.fromJson(Map<String, dynamic>.from(rawClientInfo))
          : const ClientInfo(),
      appointmentId: json['appointmentId'] as String?,
      saleItems:
          (json['saleItems'] as List<dynamic>?)
              ?.whereType<Map>()
              .map((item) => SaleItem.fromJson(Map<String, dynamic>.from(item)))
              .toList() ??
          const [],
      description: json['description'] as String? ?? '',
      status: json['status'] as String? ?? InvoiceStatus.draft,
      financialStatus:
          json['financialStatus'] as String? ?? FinancialStatus.pending,
      paymentType: json['paymentType'] as String? ?? PaymentType.cash,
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
      mixedPayments:
          (json['mixedPayments'] as List<dynamic>?)
              ?.whereType<Map>()
              .map(
                (part) =>
                    MixedPaymentPart.fromJson(Map<String, dynamic>.from(part)),
              )
              .toList() ??
          const [],
      discountType: json['discountType'] as String?,
      discountValue: (json['discountValue'] as num?)?.toInt() ?? 0,
      itemDiscounts: (json['itemDiscounts'] as num?)?.toInt() ?? 0,
      invoiceDiscount: (json['invoiceDiscount'] as num?)?.toInt() ?? 0,
      subTotal: (json['subTotal'] as num?)?.toInt() ?? 0,
      totalIva: (json['totalIva'] as num?)?.toInt() ?? 0,
      totalCost: (json['totalCost'] as num?)?.toInt() ?? 0,
      total: (json['total'] as num?)?.toInt() ?? 0,
      amountPaid: (json['amountPaid'] as num?)?.toInt() ?? 0,
      paidAt: (json['paidAt'] as num?)?.toInt(),
      completedAt: (json['completedAt'] as num?)?.toInt(),
      cancelledAt: (json['cancelledAt'] as num?)?.toInt(),
      cancellationReason: json['cancellationReason'] as String?,
      createdBy: rawCreatedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCreatedBy))
          : const UserInfo(),
      completedBy: rawCompletedBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCompletedBy))
          : null,
      cancelledBy: rawCancelledBy is Map
          ? UserInfo.fromJson(Map<String, dynamic>.from(rawCancelledBy))
          : null,
      cancellationRequestId: json['cancellationRequestId'] as String?,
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
    'bankAccountSnapshot': bankAccountSnapshot?.toJson(),
    'createdBy': createdBy.toJson(),
    'completedBy': completedBy?.toJson(),
    'cancelledBy': cancelledBy?.toJson(),
    'cancellationRequestId': cancellationRequestId,
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
