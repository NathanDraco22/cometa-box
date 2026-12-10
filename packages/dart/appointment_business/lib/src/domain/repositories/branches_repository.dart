import '../../data/branches_data_source.dart';
import '../../domain/models/branch_model/branch_model.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class BranchesRepository with ReactiveRepository<BranchInDb> {
  final BranchesDataSource branchesDataSource;

  BranchesRepository(this.branchesDataSource);

  Future<BranchInDb> createBranch(CreateBranch createBranch) async {
    final result = await branchesDataSource.createBranch(createBranch.toJson());
    final newBranch = BranchInDb.fromJson(result);
    notifyItemCreated(newBranch);
    return newBranch;
  }

  Future<List<BranchInDb>> getAllBranches() async {
    final results = await branchesDataSource.getAllBranches();
    final response = ListResponse<BranchInDb>.fromJson(
      results,
      BranchInDb.fromJson,
    );

    return response.data;
  }

  Future<BranchInDb?> getBranchById(String branchId) async {
    final result = await branchesDataSource.getBranchById(branchId);
    if (result == null) return null;
    return BranchInDb.fromJson(result);
  }

  Future<List<BranchInDb>> searchBranchByKeyword(String keyword) async {
    final result = await branchesDataSource.searchBranchByKeyword(keyword);
    final response = ListResponse<BranchInDb>.fromJson(
      result,
      BranchInDb.fromJson,
    );
    return response.data;
  }

  Future<BranchInDb?> updateBranchById(
    String branchId,
    UpdateBranch branch,
  ) async {
    final result = await branchesDataSource.updateBranchById(
      branchId,
      branch.toJson(),
    );
    if (result == null) return null;

    final updatedBranch = BranchInDb.fromJson(result);
    notifyItemUpdated(updatedBranch);
    return updatedBranch;
  }

  Future<BranchInDb?> deleteBranchById(String branchId) async {
    final result = await branchesDataSource.deleteBranchById(branchId);
    if (result == null) return null;

    final deletedBranch = BranchInDb.fromJson(result);
    notifyItemDeleted(deletedBranch);
    return deletedBranch;
  }
}
