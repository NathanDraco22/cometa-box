import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('Modelos comunes de pago', () {
    test('PaymentDetail.fromJson/toJson conserva sus campos', () {
      final detail = PaymentDetail.fromJson({
        'paidCurrency': 'USD',
        'tenderedAmount': 5000,
        'exchangeRate': 36.5,
        'changeAmount': 250,
      });

      expect(detail.paidCurrency, 'USD');
      expect(detail.tenderedAmount, 5000);
      expect(detail.exchangeRate, 36.5);
      expect(detail.changeAmount, 250);
      expect(detail.toJson(), {
        'paidCurrency': 'USD',
        'tenderedAmount': 5000,
        'exchangeRate': 36.5,
        'changeAmount': 250,
      });
    });

    test('PaymentDetail aplica defaults defensivos', () {
      final detail = PaymentDetail.fromJson({});

      expect(detail.paidCurrency, '');
      expect(detail.tenderedAmount, 0);
      expect(detail.exchangeRate, 1);
      expect(detail.changeAmount, 0);
    });

    test('MixedPaymentPart anida PaymentDetail y omite nulos', () {
      final part = MixedPaymentPart.fromJson({
        'method': 'cash',
        'amount': 1000,
        'bankReference': '',
        'paymentDetail': {
          'paidCurrency': 'NIO',
          'tenderedAmount': 1200,
          'exchangeRate': 1,
          'changeAmount': 200,
        },
      });

      expect(part.method, 'cash');
      expect(part.amount, 1000);
      expect(part.paymentDetail!.changeAmount, 200);
      expect(part.toJson()['paymentDetail'], {
        'paidCurrency': 'NIO',
        'tenderedAmount': 1200,
        'exchangeRate': 1,
        'changeAmount': 200,
      });

      const empty = MixedPaymentPart(method: 'card', amount: 500);
      expect(empty.toJson()['paymentDetail'], isNull);
      expect(empty.toJson()['bankAccountId'], isNull);
      expect(empty.toJson()['bankAccountSnapshot'], isNull);
    });

    test('MixedPaymentPart anida el snapshot de cuenta bancaria', () {
      final part = MixedPaymentPart.fromJson({
        'method': 'card',
        'amount': 500,
        'bankReference': 'REF-1',
        'bankAccountId': 'ba-1',
        'bankAccountSnapshot': {
          'id': 'ba-1',
          'bankCode': 'HN_BAC',
          'bankName': 'BAC Credomatic Honduras',
          'accountName': 'BAC Ventas POS',
          'holderName': 'Inversiones Neptuno S.A.',
          'accountNumber': '741234567',
        },
      });

      expect(part.bankAccountId, 'ba-1');
      expect(part.bankAccountSnapshot!.accountName, 'BAC Ventas POS');
      expect(part.toJson()['bankAccountId'], 'ba-1');
      expect(part.toJson()['bankAccountSnapshot'], {
        'id': 'ba-1',
        'bankCode': 'HN_BAC',
        'bankName': 'BAC Credomatic Honduras',
        'accountName': 'BAC Ventas POS',
        'holderName': 'Inversiones Neptuno S.A.',
        'accountNumber': '741234567',
      });
    });
  });

  group('Modelos comunes de cliente y producto', () {
    test('ClientInfo y UserInfo hacen roundtrip', () {
      final client = ClientInfo.fromJson({
        'id': 'client-1',
        'fullName': 'María',
        'phone': '555',
        'email': 'maria@example.com',
      });

      expect(client.email, 'maria@example.com');
      expect(client.toJson(), {
        'id': 'client-1',
        'fullName': 'María',
        'phone': '555',
        'email': 'maria@example.com',
      });

      final user = UserInfo.fromJson({
        'id': 'user-1',
        'username': 'ana',
        'fullName': 'Ana',
      });
      expect(user.toJson(), {
        'id': 'user-1',
        'username': 'ana',
        'fullName': 'Ana',
      });
    });

    test('ProductItem incluye hasIva y productType', () {
      final product = ProductItem.fromJson({
        'id': 'prod-1',
        'name': 'Café',
        'code': 'CAF',
        'unitName': 'libra',
        'brandName': 'Marca',
        'categoryName': 'Bebidas',
        'tags': ['caliente'],
        'productType': 'item',
        'mainImage': 'https://img',
        'hasIva': true,
      });

      expect(product.productType, ProductType.item);
      expect(product.hasIva, isTrue);
      expect(product.tags, ['caliente']);
      expect(product.toJson()['productType'], 'item');
      expect(product.toJson()['hasIva'], isTrue);
    });

    test('SaleItem hace roundtrip completo', () {
      final item = SaleItem.fromJson({
        'product': {
          'id': 'prod-1',
          'name': 'Café',
          'productType': 'service',
          'hasIva': true,
        },
        'selectedPrice': 2,
        'quantity': 3,
        'cost': 100,
        'price': 200,
        'subTotal': 600,
        'discountType': 'percentage',
        'discountValue': 10,
        'totalDiscount': 60,
        'iva': 81,
        'total': 621,
        'invoiceItemIndex': 0,
      });

      expect(item.product.productType, ProductType.service);
      expect(item.product.hasIva, isTrue);
      expect(item.quantity, 3);
      expect(item.total, 621);
      expect(item.invoiceItemIndex, 0);
      expect(item.toJson()['discountType'], 'percentage');
      expect(item.toJson()['product'], isA<Map<String, dynamic>>());
    });
  });

  group('InvoiceInDb', () {
    test('fromJson/toJson conserva campos y calcula getters', () {
      final invoice = InvoiceInDb.fromJson({
        'id': 'inv-1',
        'docNumber': 'FAC-000001',
        'clientId': 'client-1',
        'clientInfo': {
          'id': 'client-1',
          'fullName': 'María',
          'phone': '555',
          'email': 'maria@example.com',
        },
        'appointmentId': 'appt-1',
        'saleItems': [
          {
            'product': {'id': 'prod-1', 'name': 'Café', 'hasIva': true},
            'quantity': 2,
            'price': 500,
            'subTotal': 1000,
            'totalDiscount': 100,
            'iva': 135,
            'total': 1035,
          },
        ],
        'description': 'Venta',
        'status': 'completed',
        'financialStatus': 'partiallyPaid',
        'paymentType': 'cash',
        'bankReference': '',
        'bankAccountId': 'ba-1',
        'bankAccountSnapshot': {
          'id': 'ba-1',
          'bankCode': 'HN_BAC',
          'bankName': 'BAC Credomatic Honduras',
          'accountName': 'BAC Ventas POS',
          'holderName': 'Inversiones Neptuno S.A.',
          'accountNumber': '741234567',
        },
        'paymentDetail': {
          'paidCurrency': 'NIO',
          'tenderedAmount': 1000,
          'exchangeRate': 1,
          'changeAmount': 0,
        },
        'mixedPayments': [],
        'discountType': 'amount',
        'discountValue': 50,
        'itemDiscounts': 100,
        'invoiceDiscount': 50,
        'subTotal': 1000,
        'totalIva': 135,
        'totalCost': 600,
        'total': 1085,
        'amountPaid': 300,
        'paidAt': null,
        'completedAt': 2000,
        'cancelledAt': null,
        'cancellationReason': null,
        'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'completedBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'cancelledBy': null,
        'cancellationRequestId': 'anf-1',
        'searchPrefixes': ['FAC'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
      });

      expect(invoice.docNumber, 'FAC-000001');
      expect(invoice.saleItems, hasLength(1));
      expect(invoice.saleItems.first.product.hasIva, isTrue);
      expect(invoice.clientInfo.email, 'maria@example.com');
      expect(invoice.createdBy.username, 'ana');
      expect(invoice.completedBy!.fullName, 'Ana');
      expect(invoice.cancelledBy, isNull);
      expect(invoice.cancellationRequestId, 'anf-1');
      expect(invoice.bankAccountId, 'ba-1');
      expect(invoice.bankAccountSnapshot!.bankName, 'BAC Credomatic Honduras');
      expect(invoice.totalDiscount, 150);
      expect(invoice.totalRemaining, 785);

      final json = invoice.toJson();
      expect(json['id'], 'inv-1');
      expect(json['docNumber'], 'FAC-000001');
      expect(json['clientInfo'], isA<Map<String, dynamic>>());
      expect(json['bankAccountSnapshot'], isA<Map<String, dynamic>>());
      expect(json['createdBy'], isA<Map<String, dynamic>>());
      expect(json['searchPrefixes'], ['FAC']);
      expect(json['status'], InvoiceStatus.completed);
    });

    test('totalRemaining nunca es negativo', () {
      const invoice = InvoiceInDb(
        id: 'inv-1',
        clientId: 'client-1',
        total: 100,
        amountPaid: 150,
      );

      expect(invoice.totalRemaining, 0);
    });
  });

  group('CreateInvoice / UpdateInvoice', () {
    test('CreateInvoice.toJson solo envía campos de negocio', () {
      const invoice = CreateInvoice(
        clientId: 'client-1',
        appointmentId: 'appt-1',
        saleItems: [
          SaleItem(quantity: 1, price: 1000, subTotal: 1000, total: 1000),
        ],
        description: 'Venta',
        status: InvoiceStatus.draft,
        paymentType: PaymentType.card,
        bankReference: 'REF-1',
        bankAccountId: 'ba-1',
        paymentDetail: PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1000,
          changeAmount: 0,
        ),
        discountType: DiscountType.amount,
        discountValue: 50,
      );

      final json = invoice.toJson();
      expect(json.keys, {
        'clientId',
        'appointmentId',
        'branchId',
        'saleItems',
        'description',
        'status',
        'paymentType',
        'bankReference',
        'bankAccountId',
        'paymentDetail',
        'mixedPayments',
        'discountType',
        'discountValue',
      });
      expect(json['bankAccountId'], 'ba-1');
      expect(json['saleItems'], hasLength(1));
      expect(json['paymentDetail'], isA<Map<String, dynamic>>());
      expect(json.containsKey('docNumber'), isFalse);
      expect(json.containsKey('total'), isFalse);
      expect(json.containsKey('financialStatus'), isFalse);
    });

    test('UpdateInvoice.toJson omite nulls', () {
      const update = UpdateInvoice(
        description: 'Actualizada',
        paymentType: PaymentType.transfer,
        bankAccountId: 'ba-1',
        discountValue: 25,
      );

      expect(update.toJson(), {
        'description': 'Actualizada',
        'paymentType': 'transfer',
        'bankAccountId': 'ba-1',
        'discountValue': 25,
      });
      expect(const UpdateInvoice().toJson(), isEmpty);
    });
  });

  group('InvoiceQueryParams', () {
    test('toMap stringifica booleanos/enteros y omite nulls', () {
      const params = InvoiceQueryParams(
        status: 'completed',
        financialStatus: 'pending',
        clientId: 'client-1',
        appointmentId: 'appt-1',
        paymentType: 'cash',
        startDate: 1000,
        endDate: 2000,
        byPaidAt: true,
        excludeCancelled: false,
        limit: 10,
        offset: 20,
      );

      expect(params.toMap(), {
        'status': 'completed',
        'financialStatus': 'pending',
        'clientId': 'client-1',
        'appointmentId': 'appt-1',
        'paymentType': 'cash',
        'startDate': '1000',
        'endDate': '2000',
        'byPaidAt': 'true',
        'excludeCancelled': 'false',
        'limit': '10',
        'offset': '20',
      });
    });

    test('toMap vacío cuando no hay filtros', () {
      expect(const InvoiceQueryParams().toMap(), isEmpty);
    });
  });
}
