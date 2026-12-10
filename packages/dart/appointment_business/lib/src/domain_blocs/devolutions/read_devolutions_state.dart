part of 'read_devolutions_cubit.dart';

sealed class ReadDevolutionState {}

final class ReadDevolutionInitial extends ReadDevolutionState {}

final class ReadDevolutionLoading extends ReadDevolutionState {}

class ReadDevolutionSuccess extends ReadDevolutionState {
  final List<DevolutionInDb> items;
  List<DevolutionInDb> newItems;
  List<DevolutionInDb> updatedItems;
  List<DevolutionInDb> deletedItems;

  ReadDevolutionSuccess(
    this.items, {
    this.newItems = const [],
    this.updatedItems = const [],
    this.deletedItems = const [],
  });
}

final class ReadDevolutionRefreshing extends ReadDevolutionSuccess {
  ReadDevolutionRefreshing(
    super.items, {
    super.newItems,
    super.updatedItems,
    super.deletedItems,
  });

  factory ReadDevolutionRefreshing.fromSuccess(ReadDevolutionSuccess success) =>
      ReadDevolutionRefreshing(
        success.items,
        newItems: success.newItems,
        updatedItems: success.updatedItems,
        deletedItems: success.deletedItems,
      );
}

final class ReadDevolutionError extends ReadDevolutionState
    with ErrorMessageMixin {
  ReadDevolutionError(this.error);

  @override
  final ApiError error;
}
