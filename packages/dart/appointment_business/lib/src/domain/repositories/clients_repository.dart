import '../../data/clients_data_source.dart';
import '../../domain/models/client_model/client_model.dart';
import '../../domain/query_params/client_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class ClientsRepository with ReactiveRepository<ClientInDb> {
  final ClientsDataSource clientsDataSource;

  ClientsRepository(this.clientsDataSource);

  Future<ClientInDb> createClient(CreateClient createClient) async {
    final result = await clientsDataSource.createClient(createClient.toJson());
    final newClient = ClientInDb.fromJson(result);
    notifyItemCreated(newClient);
    return newClient;
  }

  Future<List<ClientInDb>> getAllClients({ClientQueryParams? params}) async {
    final results = await clientsDataSource.getAllClients(params: params);
    final response = ListResponse<ClientInDb>.fromJson(
      results,
      ClientInDb.fromJson,
    );

    return response.data;
  }

  Future<ClientInDb?> getClientById(String clientId) async {
    final result = await clientsDataSource.getClientById(clientId);
    if (result == null) return null;
    return ClientInDb.fromJson(result);
  }

  Future<List<ClientInDb>> searchClientByKeyword(String keyword) {
    return getAllClients(params: ClientQueryParams(search: keyword));
  }

  Future<ClientInDb?> updateClientById(
    String clientId,
    UpdateClient client,
  ) async {
    final result = await clientsDataSource.updateClientById(
      clientId,
      client.toJson(),
    );
    if (result == null) return null;

    final updatedClient = ClientInDb.fromJson(result);
    notifyItemUpdated(updatedClient);
    return updatedClient;
  }

  Future<ClientInDb?> deleteClientById(String clientId) async {
    final result = await clientsDataSource.deleteClientById(clientId);
    if (result == null) return null;

    final deletedClient = ClientInDb.fromJson(result);
    notifyItemDeleted(deletedClient);
    return deletedClient;
  }
}
