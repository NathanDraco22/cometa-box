import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> _invoiceJson = <String, dynamic>{
  'id': 'inv-1',
  'docNumber': 'FAC-000001',
  'clientId': 'client-1',
  'clientInfo': {'id': 'client-1', 'fullName': 'María', 'phone': '555'},
  'saleItems': [],
  'status': 'completed',
  'financialStatus': 'paid',
  'paymentType': 'cash',
  'total': 1000,
  'amountPaid': 1000,
  'createdAt': 1000,
};

class FakeReportInvoicesDataSource extends FakeHttpService
    implements InvoicesDataSource {
  Map<String, dynamic> totalsResult = {
    'count': 2,
    'total': 3000,
    'totalCost': 1200,
    'amountPaid': 2500,
    'totalRemaining': 500,
  };
  Map<String, dynamic> totalsByPaymentTypeResult = {
    'count': 2,
    'data': [
      {'paymentType': 'cash', 'count': 1, 'total': 1000},
      {'paymentType': 'card', 'count': 1, 'total': 2000},
    ],
  };
  Map<String, dynamic> productSalesResult = {
    'count': 1,
    'data': [
      {
        'productId': 'prod-1',
        'name': 'Café',
        'quantity': 3,
        'total': 1500,
        'totalCost': 600,
      },
    ],
  };
  Map<String, dynamic> invoicesByProductResult = {
    'count': 1,
    'data': [_invoiceJson],
  };
  Map<String, dynamic> productSalesTotalResult = {
    'productId': 'prod-1',
    'name': 'Café',
    'quantity': 3,
    'total': 1500,
    'totalCost': 600,
  };

  InvoiceQueryParams? lastTotalsParams;
  InvoiceQueryParams? lastTotalsByTypeParams;
  String? lastProductId;
  int? lastLimit;
  int? lastOffset;
  String? lastTotalProductId;

  @override
  Future<Map<String, dynamic>> getInvoiceTotals({
    InvoiceQueryParams? params,
  }) async {
    lastTotalsParams = params;
    return totalsResult;
  }

  @override
  Future<Map<String, dynamic>> getInvoiceTotalsByPaymentType({
    InvoiceQueryParams? params,
  }) async {
    lastTotalsByTypeParams = params;
    return totalsByPaymentTypeResult;
  }

  @override
  Future<Map<String, dynamic>> getProductSales() async {
    return productSalesResult;
  }

  @override
  Future<Map<String, dynamic>> getInvoicesByProduct(
    String productId, {
    int? limit,
    int? offset,
  }) async {
    lastProductId = productId;
    lastLimit = limit;
    lastOffset = offset;
    return invoicesByProductResult;
  }

  @override
  Future<Map<String, dynamic>> getProductSalesTotal(String productId) async {
    lastTotalProductId = productId;
    return productSalesTotalResult;
  }

  @override
  Future<Map<String, dynamic>> createInvoice(
    Map<String, dynamic> invoice,
  ) async {
    return {'id': 'inv-new', ...invoice};
  }

  @override
  Future<Map<String, dynamic>> getAllInvoices({
    InvoiceQueryParams? params,
  }) async {
    return {
      'count': 1,
      'data': [_invoiceJson],
    };
  }

  @override
  Future<Map<String, dynamic>?> getInvoiceById(String invoiceId) async {
    return _invoiceJson;
  }

  @override
  Future<Map<String, dynamic>?> getInvoiceByDocNumber(String docNumber) async {
    return _invoiceJson;
  }

  @override
  Future<Map<String, dynamic>> getInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    return {
      'count': 1,
      'data': [_invoiceJson],
    };
  }

  @override
  Future<Map<String, dynamic>> getPendingInvoicesByClient(
    String clientId, {
    int? limit,
    int? offset,
  }) async {
    return {
      'count': 1,
      'data': [_invoiceJson],
    };
  }

  @override
  Future<Map<String, dynamic>?> updateInvoiceById(
    String invoiceId,
    Map<String, dynamic> invoice,
  ) async {
    return {..._invoiceJson, ...invoice};
  }

  @override
  Future<Map<String, dynamic>> completeInvoice(String invoiceId) async {
    return _invoiceJson;
  }

  @override
  Future<Map<String, dynamic>> cancelInvoice(
    String invoiceId, {
    String? reason,
  }) async {
    return {..._invoiceJson, 'status': 'cancelled'};
  }
}

void main() {
  group('Modelos de reportes de facturas', () {
    test('InvoiceTotals hace roundtrip', () {
      final totals = InvoiceTotals.fromJson({
        'count': 2,
        'total': 3000,
        'totalCost': 1200,
        'amountPaid': 2500,
        'totalRemaining': 500,
      });

      expect(totals.count, 2);
      expect(totals.total, 3000);
      expect(totals.totalCost, 1200);
      expect(totals.amountPaid, 2500);
      expect(totals.totalRemaining, 500);
      expect(totals.toJson(), {
        'count': 2,
        'total': 3000,
        'totalCost': 1200,
        'amountPaid': 2500,
        'totalRemaining': 500,
      });
    });

    test('InvoicePaymentTypeTotal hace roundtrip', () {
      final total = InvoicePaymentTypeTotal.fromJson({
        'paymentType': 'card',
        'count': 3,
        'total': 4500,
      });

      expect(total.paymentType, PaymentType.card);
      expect(total.count, 3);
      expect(total.total, 4500);
      expect(total.toJson(), {
        'paymentType': 'card',
        'count': 3,
        'total': 4500,
      });
    });

    test('ProductSalesSummary y ProductSalesTotal serializan igual', () {
      final summary = ProductSalesSummary.fromJson({
        'productId': 'prod-1',
        'name': 'Café',
        'quantity': 3,
        'total': 1500,
        'totalCost': 600,
      });
      final total = ProductSalesTotal.fromJson({
        'productId': 'prod-1',
        'name': 'Café',
        'quantity': 3,
        'total': 1500,
        'totalCost': 600,
      });

      expect(summary.toJson(), {
        'productId': 'prod-1',
        'name': 'Café',
        'quantity': 3,
        'total': 1500,
        'totalCost': 600,
      });
      expect(total, isA<ProductSalesSummary>());
      expect(total.toJson(), summary.toJson());
    });
  });

  group('InvoicesRepository reportes', () {
    test('getInvoiceTotals parsea el objeto y reenvía params', () async {
      final dataSource = FakeReportInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      const params = InvoiceQueryParams(
        clientId: 'client-1',
        excludeCancelled: true,
      );

      final totals = await repository.getInvoiceTotals(params: params);

      expect(totals.count, 2);
      expect(totals.total, 3000);
      expect(totals.totalRemaining, 500);
      expect(dataSource.lastTotalsParams, same(params));

      repository.disposeReactiveRepo();
    });

    test('getInvoiceTotalsByPaymentType parsea la lista agrupada', () async {
      final dataSource = FakeReportInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);
      const params = InvoiceQueryParams(startDate: 1000, endDate: 2000);

      final totals = await repository.getInvoiceTotalsByPaymentType(
        params: params,
      );

      expect(totals.map((t) => t.paymentType), ['cash', 'card']);
      expect(totals.last.total, 2000);
      expect(dataSource.lastTotalsByTypeParams, same(params));

      repository.disposeReactiveRepo();
    });

    test('getProductSales parsea la lista de resúmenes', () async {
      final dataSource = FakeReportInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);

      final sales = await repository.getProductSales();

      expect(sales, hasLength(1));
      expect(sales.single.productId, 'prod-1');
      expect(sales.single.quantity, 3);
      expect(sales.single.total, 1500);

      repository.disposeReactiveRepo();
    });

    test('getInvoicesByProduct parsea ListResponse y paginación', () async {
      final dataSource = FakeReportInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);

      final invoices = await repository.getInvoicesByProduct(
        'prod-1',
        limit: 10,
        offset: 5,
      );

      expect(invoices.map((i) => i.id), ['inv-1']);
      expect(dataSource.lastProductId, 'prod-1');
      expect(dataSource.lastLimit, 10);
      expect(dataSource.lastOffset, 5);

      repository.disposeReactiveRepo();
    });

    test('getProductSalesTotal parsea el resumen del producto', () async {
      final dataSource = FakeReportInvoicesDataSource();
      final repository = InvoicesRepository(dataSource);

      final total = await repository.getProductSalesTotal('prod-1');

      expect(total.productId, 'prod-1');
      expect(total.name, 'Café');
      expect(total.quantity, 3);
      expect(total.total, 1500);
      expect(total.totalCost, 600);
      expect(dataSource.lastTotalProductId, 'prod-1');

      repository.disposeReactiveRepo();
    });
  });
}
