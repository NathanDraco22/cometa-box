/// Datos públicos de un Servin devueltos por Service Manager (`/api/v1/activators`).
class PublicServinModel {
  final String name;
  final String nickname;
  final String url;
  final bool isActive;
  final bool isMultiBranch;
  final bool isUsingExpirationDate;
  final bool isDemo;

  const PublicServinModel({
    required this.name,
    required this.nickname,
    required this.url,
    required this.isActive,
    this.isMultiBranch = false,
    this.isUsingExpirationDate = true,
    this.isDemo = false,
  });

  factory PublicServinModel.fromJson(Map<String, dynamic> json) {
    return PublicServinModel(
      name: json['name'] as String? ?? '',
      nickname: json['nickname'] as String? ?? '',
      url: (json['url'] as String? ?? '').trim().replaceFirst(
        RegExp(r'/+$'),
        '',
      ),
      isActive: json['isActive'] as bool? ?? false,
      isMultiBranch: json['isMultiBranch'] as bool? ?? false,
      isUsingExpirationDate: json['isUsingExpirationDate'] as bool? ?? true,
      isDemo: json['isDemo'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() => {
    'name': name,
    'nickname': nickname,
    'url': url,
    'isActive': isActive,
    'isMultiBranch': isMultiBranch,
    'isUsingExpirationDate': isUsingExpirationDate,
    'isDemo': isDemo,
  };
}
