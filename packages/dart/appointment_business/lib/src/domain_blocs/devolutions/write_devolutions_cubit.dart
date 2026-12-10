import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/devolution_model/devolution_model.dart';
import '../../domain/repositories/devolutions_repository.dart';

part 'write_devolutions_state.dart';

class WriteDevolutionCubit extends Cubit<WriteDevolutionState> {
  WriteDevolutionCubit(this._repository) : super(WriteDevolutionInitial());

  final DevolutionsRepository _repository;

  Future<void> create(CreateDevolution createDevolution) async {
    emit(WritingDevolution());
    try {
      final item = await _repository.createDevolution(createDevolution);
      emit(DevolutionCreated(item));
      emit(WriteDevolutionInitial());
    } catch (error) {
      emit(WriteDevolutionError(ApiError.fromException(error)));
    }
  }

  Future<void> complete(String devolutionId) async {
    emit(WritingDevolution());
    try {
      final item = await _repository.completeDevolution(devolutionId);
      emit(DevolutionCompleted(item));
      emit(WriteDevolutionInitial());
    } catch (error) {
      emit(WriteDevolutionError(ApiError.fromException(error)));
    }
  }

  Future<void> cancel(String devolutionId, {String? reason}) async {
    emit(WritingDevolution());
    try {
      final item = await _repository.cancelDevolution(
        devolutionId,
        reason: reason,
      );
      emit(DevolutionCancelled(item));
      emit(WriteDevolutionInitial());
    } catch (error) {
      emit(WriteDevolutionError(ApiError.fromException(error)));
    }
  }
}
