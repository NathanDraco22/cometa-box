import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/branch_model/branch_model.dart';
import '../../domain/repositories/branches_repository.dart';

part 'write_branches_state.dart';

class WriteBranchCubit extends Cubit<WriteBranchState> {
  WriteBranchCubit(this._repository) : super(WriteBranchInitial());

  final BranchesRepository _repository;

  Future<void> create(CreateBranch createBranch) async {
    emit(WritingBranch());
    try {
      final item = await _repository.createBranch(createBranch);
      emit(BranchCreated(item));
      emit(WriteBranchInitial());
    } catch (error) {
      emit(WriteBranchError(ApiError.fromException(error)));
    }
  }

  Future<void> update(String branchId, UpdateBranch branch) async {
    emit(WritingBranch());
    try {
      final item = await _repository.updateBranchById(branchId, branch);
      if (item == null) {
        emit(WriteBranchError(ApiError(code: 'BRANCH_NOT_FOUND')));
      } else {
        emit(BranchUpdated(item));
        emit(WriteBranchInitial());
      }
    } catch (error) {
      emit(WriteBranchError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String branchId) async {
    emit(WritingBranch());
    try {
      final item = await _repository.deleteBranchById(branchId);
      if (item == null) {
        emit(WriteBranchError(ApiError(code: 'BRANCH_NOT_FOUND')));
      } else {
        emit(BranchDeleted(item));
        emit(WriteBranchInitial());
      }
    } catch (error) {
      emit(WriteBranchError(ApiError.fromException(error)));
    }
  }
}
