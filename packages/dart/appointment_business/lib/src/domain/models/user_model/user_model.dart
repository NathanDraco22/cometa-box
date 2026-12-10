/// Roles válidos de un usuario, espejo del enum del backend.
abstract final class UserRole {
  static const String admin = 'admin';
  static const String staff = 'staff';
}

class BaseUser {
  final String username;
  final String fullName;
  final String? email;
  final String? phone;
  final String role;
  final int accessLevel;
  final bool canReceiveAppointments;
  final String? telegramChatId;
  final bool isActive;
  final String defaultBranchId;

  const BaseUser({
    required this.username,
    required this.fullName,
    this.email,
    this.phone,
    this.role = UserRole.staff,
    this.accessLevel = 10,
    this.canReceiveAppointments = false,
    this.telegramChatId,
    this.isActive = true,
    this.defaultBranchId = 'ORIGIN_BRANCH',
  });

  Map<String, dynamic> toJson() => {
    'username': username,
    'fullName': fullName,
    'email': email,
    'phone': phone,
    'role': role,
    'accessLevel': accessLevel,
    'canReceiveAppointments': canReceiveAppointments,
    'telegramChatId': telegramChatId,
    'isActive': isActive,
    'defaultBranchId': defaultBranchId,
  };
}

class CreateUser extends BaseUser {
  final String password;

  const CreateUser({
    required super.username,
    required super.fullName,
    required this.password,
    super.email,
    super.phone,
    super.role,
    super.accessLevel,
    super.canReceiveAppointments,
    super.telegramChatId,
    super.isActive,
    super.defaultBranchId,
  });

  @override
  Map<String, dynamic> toJson() => {...super.toJson(), 'password': password};
}

class UpdateUser {
  final String? username;
  final String? fullName;
  final String? email;
  final String? phone;
  final String? password;
  final String? role;
  final int? accessLevel;
  final bool? canReceiveAppointments;
  final String? telegramChatId;
  final bool? isActive;
  final String? defaultBranchId;

  const UpdateUser({
    this.username,
    this.fullName,
    this.email,
    this.phone,
    this.password,
    this.role,
    this.accessLevel,
    this.canReceiveAppointments,
    this.telegramChatId,
    this.isActive,
    this.defaultBranchId,
  });

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{};
    if (username != null) map['username'] = username;
    if (fullName != null) map['fullName'] = fullName;
    if (email != null) map['email'] = email;
    if (phone != null) map['phone'] = phone;
    if (password != null) map['password'] = password;
    if (role != null) map['role'] = role;
    if (accessLevel != null) map['accessLevel'] = accessLevel;
    if (canReceiveAppointments != null) {
      map['canReceiveAppointments'] = canReceiveAppointments;
    }
    if (telegramChatId != null) map['telegramChatId'] = telegramChatId;
    if (isActive != null) map['isActive'] = isActive;
    if (defaultBranchId != null) map['defaultBranchId'] = defaultBranchId;
    return map;
  }
}

class UserInDb extends BaseUser {
  final String id;
  final List<String> searchPrefixes;
  final int createdAt;
  final int? updatedAt;
  final bool isDeleted;

  const UserInDb({
    required this.id,
    required super.username,
    required super.fullName,
    required this.createdAt,
    super.email,
    super.phone,
    super.role,
    super.accessLevel,
    super.canReceiveAppointments,
    super.telegramChatId,
    super.isActive,
    super.defaultBranchId,
    this.searchPrefixes = const [],
    this.updatedAt,
    this.isDeleted = false,
  });

  factory UserInDb.fromJson(Map<String, dynamic> json) {
    return UserInDb(
      id: json['id'] as String,
      username: json['username'] as String? ?? '',
      fullName: json['fullName'] as String? ?? '',
      email: json['email'] as String?,
      phone: json['phone'] as String?,
      role: json['role'] as String? ?? UserRole.staff,
      accessLevel: (json['accessLevel'] as num?)?.toInt() ?? 10,
      canReceiveAppointments: json['canReceiveAppointments'] as bool? ?? false,
      telegramChatId: json['telegramChatId'] as String?,
      isActive: json['isActive'] as bool? ?? true,
      defaultBranchId: json['defaultBranchId'] as String? ?? 'ORIGIN_BRANCH',
      searchPrefixes:
          (json['searchPrefixes'] as List<dynamic>?)
              ?.map((item) => item as String)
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
    'searchPrefixes': searchPrefixes,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'isDeleted': isDeleted,
  };
}
