import '../../data/devolutions_data_source.dart';
import '../../domain/models/devolution_model/devolution_model.dart';
import '../../domain/query_params/devolution_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class DevolutionsRepository with ReactiveRepository<DevolutionInDb> {
  final DevolutionsDataSource devolutionsDataSource;

  DevolutionsRepository(this.devolutionsDataSource);

  Future<DevolutionInDb> createDevolution(
    CreateDevolution createDevolution,
  ) async {
    final result = await devolutionsDataSource.createDevolution(
      createDevolution.toJson(),
    );
    final newDevolution = DevolutionInDb.fromJson(result);
    notifyItemCreated(newDevolution);
    return newDevolution;
  }

  Future<List<DevolutionInDb>> getAllDevolutions({
    DevolutionQueryParams? params,
  }) async {
    final results = await devolutionsDataSource.getAllDevolutions(
      params: params,
    );
    final response = ListResponse<DevolutionInDb>.fromJson(
      results,
      DevolutionInDb.fromJson,
    );

    return response.data;
  }

  Future<List<DevolutionInDb>> getDevolutionsByInvoice(
    String invoiceId, {
    int? limit,
    int? offset,
  }) async {
    final results = await devolutionsDataSource.getDevolutionsByInvoice(
      invoiceId,
      limit: limit,
      offset: offset,
    );
    final response = ListResponse<DevolutionInDb>.fromJson(
      results,
      DevolutionInDb.fromJson,
    );

    return response.data;
  }

  Future<DevolutionInDb?> getDevolutionByDocNumber(String docNumber) async {
    final result = await devolutionsDataSource.getDevolutionByDocNumber(
      docNumber,
    );
    if (result == null) return null;
    return DevolutionInDb.fromJson(result);
  }

  Future<DevolutionInDb?> getDevolutionById(String devolutionId) async {
    final result = await devolutionsDataSource.getDevolutionById(devolutionId);
    if (result == null) return null;
    return DevolutionInDb.fromJson(result);
  }

  Future<DevolutionInDb?> updateDevolutionById(
    String devolutionId,
    UpdateDevolution devolution,
  ) async {
    final result = await devolutionsDataSource.updateDevolutionById(
      devolutionId,
      devolution.toJson(),
    );
    if (result == null) return null;

    final updatedDevolution = DevolutionInDb.fromJson(result);
    notifyItemUpdated(updatedDevolution);
    return updatedDevolution;
  }

  Future<DevolutionInDb?> updateDevolution(
    String devolutionId,
    UpdateDevolution devolution,
  ) {
    return updateDevolutionById(devolutionId, devolution);
  }

  Future<DevolutionInDb> completeDevolution(String devolutionId) async {
    final result = await devolutionsDataSource.completeDevolution(devolutionId);
    final updatedDevolution = DevolutionInDb.fromJson(result);
    notifyItemUpdated(updatedDevolution);
    return updatedDevolution;
  }

  Future<DevolutionInDb> cancelDevolution(
    String devolutionId, {
    String? reason,
  }) async {
    final result = await devolutionsDataSource.cancelDevolution(
      devolutionId,
      reason: reason,
    );
    final updatedDevolution = DevolutionInDb.fromJson(result);
    notifyItemUpdated(updatedDevolution);
    return updatedDevolution;
  }
}
