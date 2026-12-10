import '../../data/invoice_cancellation_requests_data_source.dart';
import '../../domain/models/invoice_cancellation_request_model/invoice_cancellation_request_model.dart';
import '../../domain/query_params/invoice_cancellation_request_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class InvoiceCancellationRequestsRepository
    with ReactiveRepository<InvoiceCancellationRequestInDb> {
  final InvoiceCancellationRequestsDataSource dataSource;

  InvoiceCancellationRequestsRepository(this.dataSource);

  Future<InvoiceCancellationRequestInDb> createInvoiceCancellationRequest(
    CreateInvoiceCancellationRequest request,
  ) async {
    final result = await dataSource.createInvoiceCancellationRequest(
      request.toJson(),
    );
    final created = InvoiceCancellationRequestInDb.fromJson(result);
    notifyItemCreated(created);
    return created;
  }

  Future<List<InvoiceCancellationRequestInDb>>
  getAllInvoiceCancellationRequests({
    InvoiceCancellationRequestQueryParams? params,
  }) async {
    final results = await dataSource.getAllInvoiceCancellationRequests(
      params: params,
    );
    final response = ListResponse<InvoiceCancellationRequestInDb>.fromJson(
      results,
      InvoiceCancellationRequestInDb.fromJson,
    );
    return response.data;
  }

  Future<int> pendingCount({String? branchId}) async {
    final result = await dataSource.pendingCount(branchId: branchId);
    return (result['count'] as num?)?.toInt() ?? 0;
  }

  Future<InvoiceCancellationRequestInDb?> getInvoiceCancellationRequestById(
    String id,
  ) async {
    final result = await dataSource.getInvoiceCancellationRequestById(id);
    if (result == null) return null;
    return InvoiceCancellationRequestInDb.fromJson(result);
  }

  Future<InvoiceCancellationRequestInDb> approve(
    String id, {
    String reviewNotes = '',
  }) async {
    final body = ApproveCancellationRequestBody(reviewNotes: reviewNotes);
    final result = await dataSource.approve(id, body.toJson());
    final updated = InvoiceCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }

  Future<InvoiceCancellationRequestInDb> reject(
    String id, {
    required String reviewNotes,
  }) async {
    final body = RejectCancellationRequestBody(reviewNotes: reviewNotes);
    final result = await dataSource.reject(id, body.toJson());
    final updated = InvoiceCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }

  Future<InvoiceCancellationRequestInDb> cancel(String id) async {
    final result = await dataSource.cancel(id);
    final updated = InvoiceCancellationRequestInDb.fromJson(result);
    notifyItemUpdated(updated);
    return updated;
  }
}
