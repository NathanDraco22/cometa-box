/// Snapshot inmutable de una cuenta bancaria.
///
/// Se incrusta en facturas, recibos y pagos mixtos para conservar los datos
/// originales aunque la cuenta se renombre o se desactive. En Fase 1 solo se
/// define el modelo: la integración en documentos transaccionales llega en
/// Fase 2.
class BankAccountSnapshot {
  const BankAccountSnapshot({
    required this.id,
    required this.bankCode,
    required this.bankName,
    required this.accountName,
    required this.holderName,
    this.accountNumber = '',
  });

  final String id;
  final String bankCode;
  final String bankName;
  final String accountName;
  final String holderName;
  final String accountNumber;

  factory BankAccountSnapshot.fromJson(Map<String, dynamic> json) {
    return BankAccountSnapshot(
      id: json['id'] as String? ?? '',
      bankCode: json['bankCode'] as String? ?? '',
      bankName: json['bankName'] as String? ?? '',
      accountName: json['accountName'] as String? ?? '',
      holderName: json['holderName'] as String? ?? '',
      accountNumber: json['accountNumber'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'bankCode': bankCode,
    'bankName': bankName,
    'accountName': accountName,
    'holderName': holderName,
    'accountNumber': accountNumber,
  };
}
