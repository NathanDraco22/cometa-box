import 'dart:convert';

import 'package:appointment_business/appointment_business.dart';
import 'package:hive_ce_flutter/hive_flutter.dart';

/// Persistencia local de configuración y sesión en Hive.
class AppConfigManager {
  AppConfigManager._();
  static final AppConfigManager instance = AppConfigManager._();

  static const _boxName = 'cometabox_config';
  static const _keyBaseUrl = 'base_url';
  static const _keyServinNickname = 'servin_nickname';
  static const _keyAccessToken = 'access_token';
  static const _keyRefreshToken = 'refresh_token';
  static const _keyBranchId = 'branch_id';
  static const _keyUserJson = 'user_json';

  Box<dynamic>? _box;

  Future<void> init() async {
    await Hive.initFlutter();
    _box = await Hive.openBox<dynamic>(_boxName);
  }

  Box<dynamic> get _ensureBox {
    final box = _box;
    if (box == null) {
      throw StateError('AppConfigManager.init() debe llamarse antes de usarlo.');
    }
    return box;
  }

  String get baseUrl =>
      (_ensureBox.get(_keyBaseUrl) as String?)?.trim() ??
      AppointmentClient.defaultBaseUrl;

  Future<void> setBaseUrl(String value) async {
    final normalized = value.trim().replaceFirst(RegExp(r'/+$'), '');
    await _ensureBox.put(_keyBaseUrl, normalized);
  }

  String get servinNickname =>
      (_ensureBox.get(_keyServinNickname) as String?)?.trim() ?? '';

  Future<void> setServinNickname(String value) async {
    await _ensureBox.put(_keyServinNickname, value.trim().toLowerCase());
  }

  String get branchId =>
      (_ensureBox.get(_keyBranchId) as String?)?.trim() ??
      AppointmentClient.defaultBranchId;

  Future<void> setBranchId(String value) async {
    final normalized = value.trim();
    await _ensureBox.put(
      _keyBranchId,
      normalized.isEmpty ? AppointmentClient.defaultBranchId : normalized,
    );
  }

  String? get accessToken => _ensureBox.get(_keyAccessToken) as String?;

  String? get refreshToken => _ensureBox.get(_keyRefreshToken) as String?;

  Future<void> setTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await _ensureBox.put(_keyAccessToken, accessToken);
    await _ensureBox.put(_keyRefreshToken, refreshToken);
  }

  UserInDb? get savedUser {
    final raw = _ensureBox.get(_keyUserJson) as String?;
    if (raw == null || raw.isEmpty) return null;
    try {
      return UserInDb.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  Future<void> setSavedUser(UserInDb? user) async {
    if (user == null) {
      await _ensureBox.delete(_keyUserJson);
      return;
    }
    await _ensureBox.put(_keyUserJson, jsonEncode(user.toJson()));
  }

  Future<void> clearAuthSession() async {
    await _ensureBox.delete(_keyAccessToken);
    await _ensureBox.delete(_keyRefreshToken);
    await _ensureBox.delete(_keyUserJson);
  }

  Future<void> clearActivation() async {
    await clearAuthSession();
    await _ensureBox.delete(_keyServinNickname);
    await _ensureBox.delete(_keyBranchId);
  }
}
