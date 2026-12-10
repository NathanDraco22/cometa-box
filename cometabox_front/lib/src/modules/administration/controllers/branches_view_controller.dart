import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// Estado local de la pantalla de Sucursales (filtros y búsqueda).
class BranchesViewController extends ChangeNotifier {
  String _searchQuery = '';
  bool _onlyActive = false;

  String get searchQuery => _searchQuery;
  bool get onlyActive => _onlyActive;

  void setSearchQuery(String value) {
    final normalized = value.trim().toLowerCase();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  void setOnlyActive(bool value) {
    if (_onlyActive == value) return;
    _onlyActive = value;
    notifyListeners();
  }

  List<BranchInDb> filterBranches(
    List<BranchInDb> items, {
    List<BranchInDb> deletedItems = const [],
  }) {
    final deletedIds = deletedItems.map((b) => b.id).toSet();
    return items.where((branch) {
      if (deletedIds.contains(branch.id) || branch.isDeleted) return false;
      if (_onlyActive && !branch.isActive) return false;
      if (_searchQuery.isEmpty) return true;
      return branch.name.toLowerCase().contains(_searchQuery) ||
          branch.idCard.toLowerCase().contains(_searchQuery) ||
          branch.address.toLowerCase().contains(_searchQuery) ||
          branch.phone.toLowerCase().contains(_searchQuery) ||
          branch.email.toLowerCase().contains(_searchQuery);
    }).toList();
  }
}
