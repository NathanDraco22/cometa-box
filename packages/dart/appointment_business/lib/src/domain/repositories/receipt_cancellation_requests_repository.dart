import '../../data/receipt_cancellation_requests_data_source.dart';
import '../../domain/models/invoice_cancellation_request_model/invoice_cancellation_request_model.dart';
import '../../domain/models/receipt_cancellation_request_model/receipt_cancellation_request_model.dart';
import '../../domain/query_params/receipt_cancellation_request_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class ReceiptCancellationRequestsRepository
    with ReactiveRepository<ReceiptCancellationRequestInDb> {
  final ReceiptCancellationRequestsDataSource dataSource;

  ReceiptCancellationRequestsRepository(this.dataSource);

  Future<ReceiptCancellationRequestInDb> createReceiptCancellationRequest(
    CreateReceiptCancellationRequest request,
  ) async {
    final result = await dataSource.createReceiptCancellationRequest(
      request.toJson(),
    );
    final created = ReceiptCancellationRequestInDb.fromJson(result);
    notifyItemCreated(created);
    return created;
  }

  Future<List<ReceiptCancellationRequestInDb>>
  getAllReceiptCancellationRequests({
    ReceiptCancellationRequestQueryParams? params,
  }) async {
    final results = await dataSource.getAllReceiptCancellationRequests(
      params: params,
    );
    final response = ListResponse<ReceiptCancellationRequestInDb>.fromJson(
      results,
      ReceiptCancellationRequestInDb.fromJson,
    );
    return response.data;
  }

  Future<int> pendingCount({String? branchId}) async {
    final result = await dataSource.pendingCount(branchId: branchId);
    return (result['count'] as num?)?.toInt() ?? 0;
  }

  Future<ReceiptCancellationRequestInDb?> getReceiptCancellationRequestById(
    String id,
  ) async {
    final result = await dataSource.getReceiptCancellationRequestById(id);
    if (result == null) return null;
    return ReceiptCancellationRequestInDb.fromJson(result);
  }

  Future<ReceiptCancellationRequestInDb> approve(
    String id, {
    String reviewNotes = '',
  }) async {
    final body = ApproveCancellationRequestBody(reviewNotes: reviewNotes);
    final result = await dataSource.approve(id, body.toJson());
    final updated = ReceiptCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }

  Future<ReceiptCancellationRequestInDb> reject(
    String id, {
    required String reviewNotes,
  }) async {
    final body = RejectCancellationRequestBody(reviewNotes: reviewNotes);
    final result = await dataSource.reject(id, body.toJson());
    final updated = ReceiptCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }

  Future<ReceiptCancellationRequestInDb> cancel(String id) async {
    final result = await dataSource.cancel(id);
    final updated = ReceiptCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }
}
