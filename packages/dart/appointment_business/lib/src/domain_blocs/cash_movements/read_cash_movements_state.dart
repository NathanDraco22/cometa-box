part of 'read_cash_movements_cubit.dart';

sealed class ReadCashMovementState {}

final class ReadCashMovementInitial extends ReadCashMovementState {}

final class ReadCashMovementLoading extends ReadCashMovementState {}

class ReadCashMovementSuccess extends ReadCashMovementState {
  final List<CashMovementInDb> items;
  List<CashMovementInDb> newItems;
  List<CashMovementInDb> updatedItems;
  List<CashMovementInDb> deletedItems;
  CashMovementTotals? totals;

  ReadCashMovementSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
    this.totals,
  });
}

final class ReadCashMovementRefreshing extends ReadCashMovementSuccess {
  ReadCashMovementRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
    super.totals,
  });

  factory ReadCashMovementRefreshing.fromSuccess(
    ReadCashMovementSuccess success,
  ) => ReadCashMovementRefreshing(
    success.items,
    newItems: success.newItems,
    updatedItems: success.updatedItems,
    deletedItems: success.deletedItems,
    totals: success.totals,
  );
}

final class ReadCashMovementError extends ReadCashMovementState
    with ErrorMessageMixin {
  ReadCashMovementError(this.error);

  @override
  final ApiError error;
}
