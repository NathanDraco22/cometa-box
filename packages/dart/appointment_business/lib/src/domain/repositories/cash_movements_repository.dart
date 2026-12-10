import '../../data/cash_movements_data_source.dart';
import '../../domain/models/cash_movement_model/cash_movement_model.dart';
import '../../domain/query_params/cash_movement_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class CashMovementsRepository with ReactiveRepository<CashMovementInDb> {
  final CashMovementsDataSource cashMovementsDataSource;

  CashMovementsRepository(this.cashMovementsDataSource);

  Future<CashMovementInDb> createCashMovement(
    CreateCashMovement createCashMovement,
  ) async {
    final result = await cashMovementsDataSource.createCashMovement(
      createCashMovement.toJson(),
    );
    final newCashMovement = CashMovementInDb.fromJson(result);
    notifyItemCreated(newCashMovement);
    return newCashMovement;
  }

  Future<List<CashMovementInDb>> getAllCashMovements({
    CashMovementQueryParams? params,
  }) async {
    final results = await cashMovementsDataSource.getAllCashMovements(
      params: params,
    );
    final response = ListResponse<CashMovementInDb>.fromJson(
      results,
      CashMovementInDb.fromJson,
    );

    return response.data;
  }

  Future<CashMovementTotals> getCashMovementTotals({
    CashMovementQueryParams? params,
  }) async {
    final result = await cashMovementsDataSource.getCashMovementTotals(
      params: params,
    );
    final raw = result['data'];
    return CashMovementTotals.fromJson(
      raw is Map ? Map<String, dynamic>.from(raw) : result,
    );
  }

  Future<CashMovementInDb?> getCashMovementByDocNumber(String docNumber) async {
    final result = await cashMovementsDataSource.getCashMovementByDocNumber(
      docNumber,
    );
    if (result == null) return null;
    return CashMovementInDb.fromJson(result);
  }

  Future<CashMovementInDb?> getCashMovementById(String cashMovementId) async {
    final result = await cashMovementsDataSource.getCashMovementById(
      cashMovementId,
    );
    if (result == null) return null;
    return CashMovementInDb.fromJson(result);
  }

  Future<CashMovementInDb> updateCashMovement(
    String cashMovementId,
    UpdateCashMovement updateCashMovement,
  ) async {
    final result = await cashMovementsDataSource.updateCashMovement(
      cashMovementId,
      updateCashMovement.toJson(),
    );
    final updatedCashMovement = CashMovementInDb.fromJson(result);
    notifyItemUpdated(updatedCashMovement);
    return updatedCashMovement;
  }

  Future<CashMovementInDb> deleteCashMovement(String cashMovementId) async {
    final result = await cashMovementsDataSource.deleteCashMovement(
      cashMovementId,
    );
    final deletedCashMovement = CashMovementInDb.fromJson(result);
    notifyItemDeleted(deletedCashMovement);
    return deletedCashMovement;
  }
}
