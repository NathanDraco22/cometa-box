import '../../data/receipts_data_source.dart';
import '../../domain/models/receipt_model/receipt_model.dart';
import '../../domain/query_params/receipt_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class ReceiptsRepository with ReactiveRepository<ReceiptInDb> {
  final ReceiptsDataSource receiptsDataSource;

  ReceiptsRepository(this.receiptsDataSource);

  Future<ReceiptInDb> createReceipt(CreateReceipt createReceipt) async {
    final result = await receiptsDataSource.createReceipt(
      createReceipt.toJson(),
    );
    final newReceipt = ReceiptInDb.fromJson(result);
    notifyItemCreated(newReceipt);
    return newReceipt;
  }

  Future<List<ReceiptInDb>> getAllReceipts({ReceiptQueryParams? params}) async {
    final results = await receiptsDataSource.getAllReceipts(params: params);
    final response = ListResponse<ReceiptInDb>.fromJson(
      results,
      ReceiptInDb.fromJson,
    );

    return response.data;
  }

  Future<List<ReceiptInDb>> getReceiptsByInvoice(
    String invoiceId, {
    int? limit,
    int? offset,
  }) async {
    final results = await receiptsDataSource.getReceiptsByInvoice(
      invoiceId,
      limit: limit,
      offset: offset,
    );
    final response = ListResponse<ReceiptInDb>.fromJson(
      results,
      ReceiptInDb.fromJson,
    );

    return response.data;
  }

  Future<ReceiptTotals> getReceiptTotals({ReceiptQueryParams? params}) async {
    final result = await receiptsDataSource.getReceiptTotals(params: params);
    final raw = result['data'];
    return ReceiptTotals.fromJson(
      raw is Map ? Map<String, dynamic>.from(raw) : result,
    );
  }

  Future<List<ReceiptPaymentMethodTotal>> getReceiptTotalsByPaymentMethod({
    ReceiptQueryParams? params,
  }) async {
    final result = await receiptsDataSource.getReceiptTotalsByPaymentMethod(
      params: params,
    );
    return _extractList(result)
        .whereType<Map>()
        .map(
          (item) => ReceiptPaymentMethodTotal.fromJson(
            Map<String, dynamic>.from(item),
          ),
        )
        .toList();
  }

  Future<ReceiptInDb?> getReceiptByDocNumber(String docNumber) async {
    final result = await receiptsDataSource.getReceiptByDocNumber(docNumber);
    if (result == null) return null;
    return ReceiptInDb.fromJson(result);
  }

  Future<ReceiptInDb?> getReceiptById(String receiptId) async {
    final result = await receiptsDataSource.getReceiptById(receiptId);
    if (result == null) return null;
    return ReceiptInDb.fromJson(result);
  }

  Future<ReceiptInDb> cancelReceipt(String receiptId, {String? reason}) async {
    final result = await receiptsDataSource.cancelReceipt(
      receiptId,
      reason: reason,
    );
    final updatedReceipt = ReceiptInDb.fromJson(result);
    notifyItemUpdated(updatedReceipt);
    return updatedReceipt;
  }

  List<dynamic> _extractList(Map<String, dynamic> json) {
    final raw = json['data'] ?? json['items'];
    return raw is List ? raw : const [];
  }
}
