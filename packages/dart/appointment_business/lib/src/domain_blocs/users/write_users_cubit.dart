import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/user_model/user_model.dart';
import '../../domain/repositories/users_repository.dart';

part 'write_users_state.dart';

class WriteUserCubit extends Cubit<WriteUserState> {
  WriteUserCubit(this._repository) : super(WriteUserInitial());

  final UsersRepository _repository;

  Future<void> create(CreateUser createUser) async {
    emit(WritingUser());
    try {
      final item = await _repository.createUser(createUser);
      emit(UserCreated(item));
      emit(WriteUserInitial());
    } catch (error) {
      emit(WriteUserError(ApiError.fromException(error)));
    }
  }

  Future<void> update(String userId, UpdateUser user) async {
    emit(WritingUser());
    try {
      final item = await _repository.updateUserById(userId, user);
      if (item == null) {
        emit(WriteUserError(ApiError(code: 'USER_NOT_FOUND')));
      } else {
        emit(UserUpdated(item));
        emit(WriteUserInitial());
      }
    } catch (error) {
      emit(WriteUserError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String userId) async {
    emit(WritingUser());
    try {
      final item = await _repository.deleteUserById(userId);
      if (item == null) {
        emit(WriteUserError(ApiError(code: 'USER_NOT_FOUND')));
      } else {
        emit(UserDeleted(item));
        emit(WriteUserInitial());
      }
    } catch (error) {
      emit(WriteUserError(ApiError.fromException(error)));
    }
  }
}
