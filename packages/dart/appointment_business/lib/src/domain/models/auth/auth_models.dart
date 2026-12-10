import '../user_model/user_model.dart';

/// Intento de inicio de sesión. El backend acepta uno de los identificadores
/// (`id`, `username`, `email`, `phone`) junto con la contraseña.
class LoginAttempt {
  final String? id;
  final String? username;
  final String? email;
  final String? phone;
  final String password;

  const LoginAttempt({
    required this.password,
    this.id,
    this.username,
    this.email,
    this.phone,
  });

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{'password': password};
    if (id != null) map['id'] = id;
    if (username != null) map['username'] = username;
    if (email != null) map['email'] = email;
    if (phone != null) map['phone'] = phone;
    return map;
  }
}

class LoginResponse {
  final UserInDb user;
  final String token;
  final String refreshToken;

  const LoginResponse({
    required this.user,
    required this.token,
    required this.refreshToken,
  });

  factory LoginResponse.fromJson(Map<String, dynamic> json) {
    return LoginResponse(
      user: UserInDb.fromJson(json['user'] as Map<String, dynamic>),
      token: json['token'] as String? ?? '',
      refreshToken: json['refreshToken'] as String? ?? '',
    );
  }
}

class RefreshTokenRequest {
  final String refreshToken;

  const RefreshTokenRequest({required this.refreshToken});

  Map<String, dynamic> toJson() => {'refreshToken': refreshToken};
}

class RefreshTokenResponse {
  final String token;
  final String refreshToken;

  const RefreshTokenResponse({required this.token, required this.refreshToken});

  factory RefreshTokenResponse.fromJson(Map<String, dynamic> json) {
    return RefreshTokenResponse(
      token: json['token'] as String? ?? '',
      refreshToken: json['refreshToken'] as String? ?? '',
    );
  }
}

class CheckUserRequest {
  final String token;

  const CheckUserRequest({required this.token});

  Map<String, dynamic> toJson() => {'token': token};
}

class CheckUserResponse {
  final String status;

  const CheckUserResponse({required this.status});

  factory CheckUserResponse.fromJson(Map<String, dynamic> json) {
    return CheckUserResponse(status: json['status'] as String? ?? '');
  }
}
