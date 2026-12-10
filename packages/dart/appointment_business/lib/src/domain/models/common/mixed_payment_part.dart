import 'bank_account_snapshot.dart';
import 'payment_detail.dart';

/// Tramo individual de un pago combinado.
class MixedPaymentPart {
  const MixedPaymentPart({
    this.method = 'cash',
    this.amount = 0,
    this.bankReference = '',
    this.paymentDetail,
    this.bankAccountId,
    this.bankAccountSnapshot,
  });

  /// Método del tramo: `cash`, `card` o `transfer`.
  final String method;

  /// Monto del tramo en centavos.
  final int amount;

  final String bankReference;

  /// Presente cuando el tramo es en efectivo.
  final PaymentDetail? paymentDetail;

  /// Cuenta bancaria enviada por el cliente para tramos `card`/`transfer`.
  final String? bankAccountId;

  /// Snapshot inmutable construido por el servidor.
  final BankAccountSnapshot? bankAccountSnapshot;

  factory MixedPaymentPart.fromJson(Map<String, dynamic> json) {
    final rawDetail = json['paymentDetail'];
    final rawSnapshot = json['bankAccountSnapshot'];

    return MixedPaymentPart(
      method: json['method'] as String? ?? 'cash',
      amount: (json['amount'] as num?)?.toInt() ?? 0,
      bankReference: json['bankReference'] as String? ?? '',
      paymentDetail: rawDetail is Map
          ? PaymentDetail.fromJson(Map<String, dynamic>.from(rawDetail))
          : null,
      bankAccountId: json['bankAccountId'] as String?,
      bankAccountSnapshot: rawSnapshot is Map
          ? BankAccountSnapshot.fromJson(
              Map<String, dynamic>.from(rawSnapshot),
            )
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
    'method': method,
    'amount': amount,
    'bankReference': bankReference,
    'paymentDetail': paymentDetail?.toJson(),
    'bankAccountId': bankAccountId,
    'bankAccountSnapshot': bankAccountSnapshot?.toJson(),
  };
}
