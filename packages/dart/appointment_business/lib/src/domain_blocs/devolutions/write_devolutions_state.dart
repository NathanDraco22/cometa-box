part of 'write_devolutions_cubit.dart';

sealed class WriteDevolutionState {}

final class WriteDevolutionInitial extends WriteDevolutionState {}

final class WritingDevolution extends WriteDevolutionState {}

class WriteDevolutionSuccess extends WriteDevolutionState {
  final DevolutionInDb item;
  WriteDevolutionSuccess(this.item);
}

final class DevolutionCreated extends WriteDevolutionSuccess {
  DevolutionCreated(super.item);
}

final class DevolutionCompleted extends WriteDevolutionSuccess {
  DevolutionCompleted(super.item);
}

final class DevolutionCancelled extends WriteDevolutionSuccess {
  DevolutionCancelled(super.item);
}

final class WriteDevolutionError extends WriteDevolutionState
    with ErrorMessageMixin {
  WriteDevolutionError(this.error);

  @override
  final ApiError error;
}
