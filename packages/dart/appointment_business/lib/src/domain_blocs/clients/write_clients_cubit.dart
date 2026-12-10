import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/client_model/client_model.dart';
import '../../domain/repositories/clients_repository.dart';

part 'write_clients_state.dart';

class WriteClientCubit extends Cubit<WriteClientState> {
  WriteClientCubit(this._repository) : super(WriteClientInitial());

  final ClientsRepository _repository;

  Future<void> create(CreateClient createClient) async {
    emit(WritingClient());
    try {
      final item = await _repository.createClient(createClient);
      emit(ClientCreated(item));
      emit(WriteClientInitial());
    } catch (error) {
      emit(WriteClientError(ApiError.fromException(error)));
    }
  }

  Future<void> update(String clientId, UpdateClient client) async {
    emit(WritingClient());
    try {
      final item = await _repository.updateClientById(clientId, client);
      if (item == null) {
        emit(WriteClientError(ApiError(code: 'CLIENT_NOT_FOUND')));
      } else {
        emit(ClientUpdated(item));
        emit(WriteClientInitial());
      }
    } catch (error) {
      emit(WriteClientError(ApiError.fromException(error)));
    }
  }

  Future<void> delete(String clientId) async {
    emit(WritingClient());
    try {
      final item = await _repository.deleteClientById(clientId);
      if (item == null) {
        emit(WriteClientError(ApiError(code: 'CLIENT_NOT_FOUND')));
      } else {
        emit(ClientDeleted(item));
        emit(WriteClientInitial());
      }
    } catch (error) {
      emit(WriteClientError(ApiError.fromException(error)));
    }
  }
}
