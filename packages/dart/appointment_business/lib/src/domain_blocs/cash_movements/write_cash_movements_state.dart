part of 'write_cash_movements_cubit.dart';

sealed class WriteCashMovementState {}

final class WriteCashMovementInitial extends WriteCashMovementState {}

final class WritingCashMovement extends WriteCashMovementState {}

class WriteCashMovementSuccess extends WriteCashMovementState {
  final CashMovementInDb item;
  WriteCashMovementSuccess(this.item);
}

final class CashMovementCreated extends WriteCashMovementSuccess {
  CashMovementCreated(super.item);
}

final class CashMovementUpdated extends WriteCashMovementSuccess {
  CashMovementUpdated(super.item);
}

final class CashMovementDeleted extends WriteCashMovementSuccess {
  CashMovementDeleted(super.item);
}

final class WriteCashMovementError extends WriteCashMovementState
    with ErrorMessageMixin {
  WriteCashMovementError(this.error);

  @override
  final ApiError error;
}
