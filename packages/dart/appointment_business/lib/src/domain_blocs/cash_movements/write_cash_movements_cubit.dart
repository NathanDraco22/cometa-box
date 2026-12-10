import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/cash_movement_model/cash_movement_model.dart';
import '../../domain/repositories/cash_movements_repository.dart';

part 'write_cash_movements_state.dart';

class WriteCashMovementCubit extends Cubit<WriteCashMovementState> {
  WriteCashMovementCubit(this._repository) : super(WriteCashMovementInitial());

  final CashMovementsRepository _repository;

  Future<void> create(CreateCashMovement createCashMovement) async {
    emit(WritingCashMovement());
    try {
      final item = await _repository.createCashMovement(createCashMovement);
      emit(CashMovementCreated(item));
      emit(WriteCashMovementInitial());
    } catch (error) {
      emit(WriteCashMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> update(
    String cashMovementId,
    UpdateCashMovement updateCashMovement,
  ) async {
    emit(WritingCashMovement());
    try {
      final item = await _repository.updateCashMovement(
        cashMovementId,
        updateCashMovement,
      );
      emit(CashMovementUpdated(item));
      emit(WriteCashMovementInitial());
    } catch (error) {
      emit(WriteCashMovementError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String cashMovementId) async {
    emit(WritingCashMovement());
    try {
      final item = await _repository.deleteCashMovement(cashMovementId);
      emit(CashMovementDeleted(item));
      emit(WriteCashMovementInitial());
    } catch (error) {
      emit(WriteCashMovementError(ApiError.fromException(error)));
    }
  }
}
