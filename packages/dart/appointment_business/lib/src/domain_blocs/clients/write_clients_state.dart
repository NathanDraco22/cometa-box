part of 'write_clients_cubit.dart';

sealed class WriteClientState {}

final class WriteClientInitial extends WriteClientState {}

final class WritingClient extends WriteClientState {}

class WriteClientSuccess extends WriteClientState {
  final ClientInDb item;
  WriteClientSuccess(this.item);
}

final class ClientCreated extends WriteClientSuccess {
  ClientCreated(super.item);
}

final class ClientUpdated extends WriteClientSuccess {
  ClientUpdated(super.item);
}

final class ClientDeleted extends WriteClientSuccess {
  ClientDeleted(super.item);
}

final class WriteClientError extends WriteClientState with ErrorMessageMixin {
  WriteClientError(this.error);

  @override
  final ApiError error;
}
