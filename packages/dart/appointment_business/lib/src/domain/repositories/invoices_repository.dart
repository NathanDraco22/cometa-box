import '../../data/invoices_data_source.dart';
import '../../domain/models/invoice_model/invoice_model.dart';
import '../../domain/query_params/invoice_query_params.dart';
import '../../domain/responses/list_response.dart';
import '../../tools/reactive_repo/reactive_repository.dart';

class InvoicesRepository with ReactiveRepository<InvoiceInDb> {
  final InvoicesDataSource invoicesDataSource;

  InvoicesRepository(this.invoicesDataSource);

  Future<InvoiceInDb> createInvoice(CreateInvoice createInvoice) async {
    final result = await invoicesDataSource.createInvoice(
      createInvoice.toJson(),
    );
    final newInvoice = InvoiceInDb.fromJson(result);
    notifyItemCreated(newInvoice);
    return newInvoice;
  }

  Future<List<InvoiceInDb>> getAllInvoices({InvoiceQueryParams? params}) async {
    final results = await invoicesDataSource.getAllInvoices(params: params);
    final response = ListResponse<InvoiceInDb>.fromJson(
      results,
      InvoiceInDb.fromJson,
    );

    return response.data;
  }

  Future<InvoiceTotals> getInvoiceTotals({InvoiceQueryParams? params}) async {
    final result = await invoicesDataSource.getInvoiceTotals(params: params);
    final raw = result['data'];
    return InvoiceTotals.fromJson(
      raw is Map ? Map<String, dynamic>.from(raw) : result,
    );
  }

  Future<List<InvoicePaymentTypeTotal>> getInvoiceTotalsByPaymentType({
    InvoiceQueryParams? params,
  }) async {
    final result = await invoicesDataSource.getInvoiceTotalsByPaymentType(
      params: params,
    );
    return _extractList(result)
        .whereType<Map>()
        .map(
          (item) =>
              InvoicePaymentTypeTotal.fromJson(Map<String, dynamic>.from(item)),
        )
        .toList();
  }

  Future<List<ProductSalesSummary>> getProductSales() async {
    final result = await invoicesDataSource.getProductSales();
    return _extractList(result)
        .whereType<Map>()
        .map(
          (item) =>
              ProductSalesSummary.fromJson(Map<String, dynamic>.from(item)),
        )
        .toList();
  }

  Future<List<InvoiceInDb>> getInvoicesByProduct(
    String productId, {
    int? limit,
    int? offset,
  }) async {
    final results = await invoicesDataSource.getInvoicesByProduct(
      productId,
      limit: limit,
      offset: offset,
    );
    final response = ListResponse<InvoiceInDb>.fromJson(
      results,
      InvoiceInDb.fromJson,
    );

    return response.data;
  }

  Future<ProductSalesTotal> getProductSalesTotal(String productId) async {
    final result = await invoicesDataSource.getProductSalesTotal(productId);
    final raw = result['data'];
    return ProductSalesTotal.fromJson(
      raw is Map ? Map<String, dynamic>.from(raw) : result,
    );
  }

  Future<InvoiceInDb?> getInvoiceById(String invoiceId) async {
    final result = await invoicesDataSource.getInvoiceById(invoiceId);
    if (result == null) return null;
    return InvoiceInDb.fromJson(result);
  }

  Future<InvoiceInDb?> getInvoiceByDocNumber(String docNumber) async {
    final result = await invoicesDataSource.getInvoiceByDocNumber(docNumber);
    if (result == null) return null;
    return InvoiceInDb.fromJson(result);
  }

  Future<List<InvoiceInDb>> getInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    final results = await invoicesDataSource.getInvoicesByClient(
      clientId,
      limit: limit,
      offset: offset,
    );
    final response = ListResponse<InvoiceInDb>.fromJson(
      results,
      InvoiceInDb.fromJson,
    );

    return response.data;
  }

  Future<List<InvoiceInDb>> getPendingInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    final results = await invoicesDataSource.getPendingInvoicesByClient(
      clientId,
      limit: limit,
      offset: offset,
    );
    final response = ListResponse<InvoiceInDb>.fromJson(
      results,
      InvoiceInDb.fromJson,
    );

    return response.data;
  }

  Future<InvoiceInDb?> updateInvoiceById(
    String invoiceId,
    UpdateInvoice invoice,
  ) async {
    final result = await invoicesDataSource.updateInvoiceById(
      invoiceId,
      invoice.toJson(),
    );
    if (result == null) return null;

    final updatedInvoice = InvoiceInDb.fromJson(result);
    notifyItemUpdated(updatedInvoice);
    return updatedInvoice;
  }

  Future<InvoiceInDb> completeInvoice(String invoiceId) async {
    final result = await invoicesDataSource.completeInvoice(invoiceId);
    final updatedInvoice = InvoiceInDb.fromJson(result);
    notifyItemUpdated(updatedInvoice);
    return updatedInvoice;
  }

  Future<InvoiceInDb> cancelInvoice(String invoiceId, {String? reason}) async {
    final result = await invoicesDataSource.cancelInvoice(
      invoiceId,
      reason: reason,
    );
    final updatedInvoice = InvoiceInDb.fromJson(result);
    notifyItemUpdated(updatedInvoice);
    return updatedInvoice;
  }

  List<dynamic> _extractList(Map<String, dynamic> json) {
    final raw = json['data'] ?? json['items'];
    return raw is List ? raw : const [];
  }
}
