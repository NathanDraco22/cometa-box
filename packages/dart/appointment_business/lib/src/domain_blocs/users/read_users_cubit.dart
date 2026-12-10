import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/user_model/user_model.dart';
import '../../domain/query_params/user_query_params.dart';
import '../../domain/repositories/users_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_users_state.dart';

class ReadUserCubit extends Cubit<ReadUserState> {
  ReadUserCubit(this._repository) : super(ReadUserInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final UsersRepository _repository;
  StreamSubscription<RepoEvent<UserInDb>>? _subscription;

  Future<void> getAll({UserQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadUserSuccess) {
      emit(ReadUserRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadUserLoading());
    }
    try {
      final items = await _repository.getAllUsers(params: params);
      emit(ReadUserSuccess(items));
    } catch (error) {
      emit(ReadUserError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String userId) async {
    emit(ReadUserLoading());
    try {
      final item = await _repository.getUserById(userId);
      if (item == null) {
        emit(ReadUserError(ApiError(code: 'USER_NOT_FOUND')));
      } else {
        emit(ReadUserSuccess([item]));
      }
    } catch (error) {
      emit(ReadUserError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<UserInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markUserCreated(item);
      case RepoItemUpdated(:final item):
        markUserUpdated(item);
      case RepoItemDeleted(:final item):
        markUserDeleted(item);
    }
  }

  void markUserCreated(UserInDb item) {
    final currentState = state;
    if (currentState is ReadUserSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadUserSuccess(items, newItems: newItems));
    }
  }

  void markUserUpdated(UserInDb item) {
    final currentState = state;
    if (currentState is ReadUserSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadUserSuccess(items, updatedItems: updatedItems));
    }
  }

  void markUserDeleted(UserInDb item) {
    final currentState = state;
    if (currentState is ReadUserSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(ReadUserSuccess(currentState.items, deletedItems: deletedItems));
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
