/// Snapshot ligero del usuario que crea, completa o cancela una factura.
class UserInfo {
  const UserInfo({this.id = '', this.username = '', this.fullName = ''});

  final String id;
  final String username;
  final String fullName;

  factory UserInfo.fromJson(Map<String, dynamic> json) {
    return UserInfo(
      id: json['id'] as String? ?? '',
      username: json['username'] as String? ?? '',
      fullName: json['fullName'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'username': username,
    'fullName': fullName,
  };
}
