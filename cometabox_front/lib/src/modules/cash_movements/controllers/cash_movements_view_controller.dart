import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Estado local de la pantalla y editor de Movimientos de Caja (patrón OKF ViewController).
class CashMovementsViewController extends ChangeNotifier {
  final TextEditingController amountController = TextEditingController();
  final TextEditingController reasonController = TextEditingController();

  CashMovementType? _typeFilter;
  CashMovementType _type = CashMovementType.cashIn;

  CashMovementType? get typeFilter => _typeFilter;
  CashMovementType get type => _type;

  /// Monto en centavos parseado desde [amountController].
  int get amountInCents {
    final normalized = amountController.text.trim().replaceAll(',', '.');
    final value = double.tryParse(normalized);
    if (value == null || value <= 0) return 0;
    return (value * 100).round();
  }

  void setTypeFilter(CashMovementType? filter) {
    if (_typeFilter == filter) return;
    _typeFilter = filter;
    notifyListeners();
  }

  void setType(CashMovementType value) {
    if (_type == value) return;
    _type = value;
    notifyListeners();
  }

  void loadFrom(CashMovementInDb? initial) {
    if (initial == null) {
      resetForm();
      return;
    }
    _type = initial.type;
    amountController.text = (initial.amount / 100).toStringAsFixed(2);
    reasonController.text = initial.reason;
    notifyListeners();
  }

  void resetForm() {
    _type = CashMovementType.cashIn;
    amountController.clear();
    reasonController.clear();
    notifyListeners();
  }

  List<CashMovementInDb> filterMovements(List<CashMovementInDb> items) {
    final active = items.where((m) => !m.isDeleted);
    if (_typeFilter == null) return active.toList();
    return active.where((m) => m.type == _typeFilter).toList();
  }

  /// Construye el DTO [CreateCashMovement] para registrar un movimiento nuevo.
  CreateCashMovement toCreateCashMovement({
    String branchId = 'ORIGIN_BRANCH',
  }) {
    return CreateCashMovement(
      branchId: branchId,
      type: _type,
      amount: amountInCents,
      reason: reasonController.text.trim(),
    );
  }

  /// Construye el DTO [UpdateCashMovement] (solo `reason` es mutable).
  UpdateCashMovement toUpdateCashMovement() {
    return UpdateCashMovement(reason: reasonController.text.trim());
  }

  @override
  void dispose() {
    amountController.dispose();
    reasonController.dispose();
    super.dispose();
  }
}
