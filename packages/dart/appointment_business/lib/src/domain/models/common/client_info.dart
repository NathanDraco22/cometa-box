/// Snapshot ligero del cliente dentro de una factura.
class ClientInfo {
  const ClientInfo({
    this.id = '',
    this.fullName = '',
    this.phone = '',
    this.email,
  });

  final String id;
  final String fullName;
  final String phone;
  final String? email;

  factory ClientInfo.fromJson(Map<String, dynamic> json) {
    return ClientInfo(
      id: json['id'] as String? ?? '',
      fullName: json['fullName'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      email: json['email'] as String?,
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'fullName': fullName,
    'phone': phone,
    'email': email,
  };
}
