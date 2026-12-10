import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// Estado local de la pantalla de Usuarios (búsqueda y filtros).
class UsersViewController extends ChangeNotifier {
  String _searchQuery = '';
  String? _roleFilter;
  bool _onlyActive = false;

  String get searchQuery => _searchQuery;
  String? get roleFilter => _roleFilter;
  bool get onlyActive => _onlyActive;

  void setSearchQuery(String value) {
    final normalized = value.trim().toLowerCase();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  void setRoleFilter(String? role) {
    if (_roleFilter == role) return;
    _roleFilter = role;
    notifyListeners();
  }

  void setOnlyActive(bool value) {
    if (_onlyActive == value) return;
    _onlyActive = value;
    notifyListeners();
  }

  List<UserInDb> filterUsers(
    List<UserInDb> items, {
    List<UserInDb> deletedItems = const [],
  }) {
    final deletedIds = deletedItems.map((u) => u.id).toSet();
    return items.where((user) {
      if (deletedIds.contains(user.id) || user.isDeleted) return false;
      if (_onlyActive && !user.isActive) return false;
      if (_roleFilter != null && user.role != _roleFilter) return false;
      if (_searchQuery.isEmpty) return true;
      return user.fullName.toLowerCase().contains(_searchQuery) ||
          user.username.toLowerCase().contains(_searchQuery) ||
          (user.email?.toLowerCase().contains(_searchQuery) ?? false) ||
          (user.phone?.toLowerCase().contains(_searchQuery) ?? false);
    }).toList();
  }
}
