import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

void main() {
  group('LoginAttempt', () {
    test('toJson incluye password y solo los identificadores no nulos', () {
      const attempt = LoginAttempt(
        id: 'user-1',
        username: 'ana',
        email: 'ana@example.com',
        phone: '555',
        password: 'secret',
      );

      expect(attempt.toJson(), {
        'id': 'user-1',
        'username': 'ana',
        'email': 'ana@example.com',
        'phone': '555',
        'password': 'secret',
      });
    });

    test('toJson omite identificadores nulos pero siempre envía password', () {
      const attempt = LoginAttempt(username: 'ana', password: 'secret');
      expect(attempt.toJson(), {'password': 'secret', 'username': 'ana'});

      expect(const LoginAttempt(password: 'solo-password').toJson(), {
        'password': 'solo-password',
      });
    });
  });

  group('LoginResponse', () {
    test('fromJson parsea el usuario anidado y los tokens', () {
      final response = LoginResponse.fromJson({
        'user': sampleUserJson,
        'token': 'access-token',
        'refreshToken': 'refresh-token',
      });

      expect(response.user.id, 'user-1');
      expect(response.user.username, 'ana');
      expect(response.user.role, UserRole.admin);
      expect(response.token, 'access-token');
      expect(response.refreshToken, 'refresh-token');
    });

    test('fromJson tolera token/refreshToken ausentes', () {
      final response = LoginResponse.fromJson({
        'user': {
          'id': 'user-1',
          'username': 'ana',
          'fullName': 'Ana',
          'createdAt': 1000,
        },
      });

      expect(response.user.id, 'user-1');
      expect(response.token, '');
      expect(response.refreshToken, '');
    });
  });

  group('RefreshTokenRequest / RefreshTokenResponse', () {
    test('request toJson', () {
      const request = RefreshTokenRequest(refreshToken: 'refresh-1');
      expect(request.toJson(), {'refreshToken': 'refresh-1'});
    });

    test('response fromJson', () {
      final response = RefreshTokenResponse.fromJson({
        'token': 'access-2',
        'refreshToken': 'refresh-2',
      });
      expect(response.token, 'access-2');
      expect(response.refreshToken, 'refresh-2');
    });

    test('response fromJson tolera campos ausentes', () {
      final response = RefreshTokenResponse.fromJson({});
      expect(response.token, '');
      expect(response.refreshToken, '');
    });
  });

  group('CheckUserRequest / CheckUserResponse', () {
    test('request toJson', () {
      const request = CheckUserRequest(token: 'access-1');
      expect(request.toJson(), {'token': 'access-1'});
    });

    test('response fromJson', () {
      final response = CheckUserResponse.fromJson({'status': 'active'});
      expect(response.status, 'active');
      expect(CheckUserResponse.fromJson({}).status, '');
    });
  });
}
