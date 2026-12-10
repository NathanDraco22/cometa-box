import 'dart:async';

import 'package:bloc/bloc.dart';

import '../../core/errors/errors.dart';
import '../../domain/models/client_model/client_model.dart';
import '../../domain/query_params/client_query_params.dart';
import '../../domain/repositories/clients_repository.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

part 'read_clients_state.dart';

class ReadClientCubit extends Cubit<ReadClientState> {
  ReadClientCubit(this._repository) : super(ReadClientInitial()) {
    _subscription = _repository.eventStream.listen(_handleRepoEvent);
  }

  final ClientsRepository _repository;
  StreamSubscription<RepoEvent<ClientInDb>>? _subscription;

  Future<void> getAll({ClientQueryParams? params}) async {
    final currentState = state;
    if (currentState is ReadClientSuccess) {
      emit(ReadClientRefreshing.fromSuccess(currentState));
    } else {
      emit(ReadClientLoading());
    }
    try {
      final items = await _repository.getAllClients(params: params);
      emit(ReadClientSuccess(items));
    } catch (error) {
      emit(ReadClientError(ApiError.fromException(error)));
    }
  }

  Future<void> getById(String clientId) async {
    emit(ReadClientLoading());
    try {
      final item = await _repository.getClientById(clientId);
      if (item == null) {
        emit(ReadClientError(ApiError(code: 'CLIENT_NOT_FOUND')));
      } else {
        emit(ReadClientSuccess([item]));
      }
    } catch (error) {
      emit(ReadClientError(ApiError.fromException(error)));
    }
  }

  void _handleRepoEvent(RepoEvent<ClientInDb> event) {
    switch (event) {
      case RepoItemCreated(:final item):
        markClientCreated(item);
      case RepoItemUpdated(:final item):
        markClientUpdated(item);
      case RepoItemDeleted(:final item):
        markClientDeleted(item);
    }
  }

  void markClientCreated(ClientInDb item) {
    final currentState = state;
    if (currentState is ReadClientSuccess) {
      final items = [item, ...currentState.items.where((u) => u.id != item.id)];
      final newItems = [...currentState.newItems, item];
      emit(ReadClientSuccess(items, newItems: newItems));
    }
  }

  void markClientUpdated(ClientInDb item) {
    final currentState = state;
    if (currentState is ReadClientSuccess) {
      final items = currentState.items
          .map((u) => u.id == item.id ? item : u)
          .toList();
      final updatedItems = [...currentState.updatedItems, item];
      emit(ReadClientSuccess(items, updatedItems: updatedItems));
    }
  }

  void markClientDeleted(ClientInDb item) {
    final currentState = state;
    if (currentState is ReadClientSuccess) {
      final deletedItems = [...currentState.deletedItems, item];
      emit(ReadClientSuccess(currentState.items, deletedItems: deletedItems));
    }
  }

  @override
  Future<void> close() async {
    _subscription?.cancel();
    await super.close();
  }
}
