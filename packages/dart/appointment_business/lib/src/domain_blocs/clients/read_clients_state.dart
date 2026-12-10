part of 'read_clients_cubit.dart';

sealed class ReadClientState {}

final class ReadClientInitial extends ReadClientState {}

final class ReadClientLoading extends ReadClientState {}

class ReadClientSuccess extends ReadClientState {
  final List<ClientInDb> items;
  List<ClientInDb> newItems;
  List<ClientInDb> updatedItems;
  List<ClientInDb> deletedItems;

  ReadClientSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadClientRefreshing extends ReadClientSuccess {
  ReadClientRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadClientRefreshing.fromSuccess(ReadClientSuccess success) =>
      ReadClientRefreshing(
        success.items,
        newItems: success.newItems,
        updatedItems: success.updatedItems,
        deletedItems: success.deletedItems,
      );
}

final class ReadClientError extends ReadClientState with ErrorMessageMixin {
  ReadClientError(this.error);

  @override
  final ApiError error;
}
