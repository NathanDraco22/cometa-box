import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/branch_model/branch_model.dart';
import '../../domain/repositories/branches_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_branches_state.dart';

class ReadBranchCubit extends Cubit<ReadBranchState> {
  ReadBranchCubit(this._repository) : super(ReadBranchInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final BranchesRepository _repository;
  StreamSubscription<RepoEvent<BranchInDb>>? _subscription;

  Future<void> getAll() async {
    final currentState = state;
    if (currentState is ReadBranchSuccess) {
      emit(ReadBranchRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadBranchLoading());
    }
    try {
      final items = await _repository.getAllBranches();
      emit(ReadBranchSuccess(items));
    } catch (error) {
      emit(ReadBranchError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String branchId) async {
    emit(ReadBranchLoading());
    try {
      final item = await _repository.getBranchById(branchId);
      if (item == null) {
        emit(ReadBranchError(ApiError(code: 'BRANCH_NOT_FOUND')));
      } else {
        emit(ReadBranchSuccess([item]));
      }
    } catch (error) {
      emit(ReadBranchError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<BranchInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markBranchCreated(item);
      case RepoItemUpdated(:final item):
        markBranchUpdated(item);
      case RepoItemDeleted(:final item):
        markBranchDeleted(item);
    }
  }

  void markBranchCreated(BranchInDb item) {
    final currentState = state;
    if (currentState is ReadBranchSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(
        ReadBranchSuccess(
          items,
          newItems: newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markBranchUpdated(BranchInDb item) {
    final currentState = state;
    if (currentState is ReadBranchSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(
        ReadBranchSuccess(
          items,
          newItems: currentState.newItems,
          updatedItems: updatedItems,
          deletedItems: currentState.deletedItems,
        ),
      );
    }
  }

  void markBranchDeleted(BranchInDb item) {
    final currentState = state;
    if (currentState is ReadBranchSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(
        ReadBranchSuccess(
          currentState.items,
          newItems: currentState.newItems,
          updatedItems: currentState.updatedItems,
          deletedItems: deletedItems,
        ),
      );
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
