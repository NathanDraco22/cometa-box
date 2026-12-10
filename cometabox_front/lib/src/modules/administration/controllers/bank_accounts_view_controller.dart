import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// Estado local de la pantalla de Cuentas Bancarias (búsqueda y filtros).
class BankAccountsViewController extends ChangeNotifier {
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

  List<BankAccountInDb> filterAccounts(
    List<BankAccountInDb> items, {
    List<BankAccountInDb> deletedItems = const [],
  }) {
    final deletedIds = deletedItems.map((a) => a.id).toSet();
    return items.where((account) {
      if (deletedIds.contains(account.id) || account.isDeleted) return false;
      if (_onlyActive && !account.isActive) return false;
      if (_searchQuery.isEmpty) return true;
      return account.bankName.toLowerCase().contains(_searchQuery) ||
          account.accountName.toLowerCase().contains(_searchQuery) ||
          account.holderName.toLowerCase().contains(_searchQuery) ||
          account.accountNumber.toLowerCase().contains(_searchQuery) ||
          account.bankCode.toLowerCase().contains(_searchQuery);
    }).toList();
  }
}
