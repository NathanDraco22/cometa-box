import '../../data/users_data_source.dart';
import '../../domain/models/user_model/user_model.dart';
import '../../domain/query_params/user_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class UsersRepository with ReactiveRepository<UserInDb> {
  final UsersDataSource usersDataSource;

  UsersRepository(this.usersDataSource);

  Future<UserInDb> createUser(CreateUser createUser) async {
    final result = await usersDataSource.createUser(createUser.toJson());
    final newUser = UserInDb.fromJson(result);
    notifyItemCreated(newUser);
    return newUser;
  }

  Future<List<UserInDb>> getAllUsers({UserQueryParams? params}) async {
    final results = await usersDataSource.getAllUsers(params: params);
    final response = ListResponse<UserInDb>.fromJson(
      results,
      UserInDb.fromJson,
    );

    return response.data;
  }

  Future<UserInDb?> getUserById(String userId) async {
    final result = await usersDataSource.getUserById(userId);
    if (result == null) return null;
    return UserInDb.fromJson(result);
  }

  Future<List<UserInDb>> searchUserByKeyword(String keyword) {
    return getAllUsers(params: UserQueryParams(search: keyword));
  }

  Future<UserInDb?> updateUserById(String userId, UpdateUser user) async {
    final result = await usersDataSource.updateUserById(userId, user.toJson());
    if (result == null) return null;

    final updatedUser = UserInDb.fromJson(result);
    notifyItemUpdated(updatedUser);
    return updatedUser;
  }

  Future<UserInDb?> deleteUserById(String userId) async {
    final result = await usersDataSource.deleteUserById(userId);
    if (result == null) return null;

    final deletedUser = UserInDb.fromJson(result);
    notifyItemDeleted(deletedUser);
    return deletedUser;
  }
}
