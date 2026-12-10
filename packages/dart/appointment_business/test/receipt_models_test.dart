import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('AppliedInvoice', () {
    test('fromJson/toJson conserva sus campos', () {
      final applied = AppliedInvoice.fromJson({
        'invoiceId': 'inv-1',
        'docNumber': 'FAC-000001',
        'amountApplied': 1500,
      });

      expect(applied.invoiceId, 'inv-1');
      expect(applied.docNumber, 'FAC-000001');
      expect(applied.amountApplied, 1500);
      expect(applied.toJson(), {
        'invoiceId': 'inv-1',
        'docNumber': 'FAC-000001',
        'amountApplied': 1500,
      });
    });

    test('aplica defaults defensivos', () {
      final applied = AppliedInvoice.fromJson({});

      expect(applied.invoiceId, '');
      expect(applied.docNumber, '');
      expect(applied.amountApplied, 0);
    });
  });

  group('CreateReceipt', () {
    test('toJson solo envía campos de negocio', () {
      const receipt = CreateReceipt(
        clientId: 'client-1',
        appliedInvoices: [
          AppliedInvoice(
            invoiceId: 'inv-1',
            docNumber: 'FAC-000001',
            amountApplied: 1000,
          ),
        ],
        paymentMethod: PaymentMethod.transfer,
        bankReference: 'REF-1',
        bankAccountId: 'ba-1',
        paymentDetail: PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1500,
          changeAmount: 500,
        ),
        total: 1000,
      );

      final json = receipt.toJson();
      expect(json.keys, {
        'clientId',
        'branchId',
        'appliedInvoices',
        'paymentMethod',
        'bankReference',
        'bankAccountId',
        'paymentDetail',
        'total',
      });
      expect(json['bankAccountId'], 'ba-1');
      expect(json.containsKey('clientInfo'), isFalse);
      expect(json.containsKey('isMixedPayment'), isFalse);
      expect(json.containsKey('bankAccountSnapshot'), isFalse);
      expect(json['appliedInvoices'], hasLength(1));
      expect(json['paymentDetail'], isA<Map<String, dynamic>>());
    });
  });

  group('ReceiptInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final receipt = ReceiptInDb.fromJson({
        'id': 'rec-1',
        'docNumber': 'REC-000001',
        'clientId': 'client-1',
        'clientInfo': {
          'id': 'client-1',
          'fullName': 'María López',
          'phone': '555',
          'email': 'maria@example.com',
        },
        'appliedInvoices': [
          {
            'invoiceId': 'inv-1',
            'docNumber': 'FAC-000001',
            'amountApplied': 1000,
          },
        ],
        'paymentMethod': 'transfer',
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
        'paymentDetail': {
          'paidCurrency': 'NIO',
          'tenderedAmount': 1500,
          'exchangeRate': 1,
          'changeAmount': 500,
        },
        'total': 1000,
        'isMixedPayment': false,
        'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'cancelledAt': null,
        'cancelledBy': null,
        'cancellationReason': null,
        'cancellationRequestId': 'anr-1',
        'searchPrefixes': ['rec', 'REC-000001'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
        'deletedAt': null,
      });

      expect(receipt.id, 'rec-1');
      expect(receipt.docNumber, 'REC-000001');
      expect(receipt.clientInfo.fullName, 'María López');
      expect(receipt.appliedInvoices.single.amountApplied, 1000);
      expect(receipt.paymentDetail!.changeAmount, 500);
      expect(receipt.createdBy.username, 'ana');
      expect(receipt.cancellationRequestId, 'anr-1');
      expect(receipt.bankAccountId, 'ba-1');
      expect(receipt.bankAccountSnapshot!.accountName, 'BAC Ventas POS');
      expect(receipt.isCancelled, isFalse);

      final json = receipt.toJson();
      expect(json['id'], 'rec-1');
      expect(json['clientInfo'], isA<Map<String, dynamic>>());
      expect(json['bankAccountId'], 'ba-1');
      expect(json['bankAccountSnapshot'], isA<Map<String, dynamic>>());
      expect(json['createdBy'], isA<Map<String, dynamic>>());
      expect(json['searchPrefixes'], ['rec', 'REC-000001']);
      expect(json['isDeleted'], isFalse);
      expect(json.containsKey('deletedAt'), isTrue);
    });

    test('fromJson aplica defaults y detecta cancelados', () {
      final receipt = ReceiptInDb.fromJson({
        'id': 'rec-2',
        'clientId': 'client-1',
        'cancelledAt': 3000,
        'isDeleted': true,
      });

      expect(receipt.docNumber, '');
      expect(receipt.appliedInvoices, isEmpty);
      expect(receipt.paymentMethod, PaymentMethod.cash);
      expect(receipt.isCancelled, isTrue);
      expect(receipt.isMixedPayment, isFalse);
    });
  });

  group('Totales de recibos', () {
    test('ReceiptTotals hace roundtrip', () {
      final totals = ReceiptTotals.fromJson({'count': 3, 'total': 7500});

      expect(totals.count, 3);
      expect(totals.total, 7500);
      expect(totals.toJson(), {'count': 3, 'total': 7500});
    });

    test('ReceiptPaymentMethodTotal hace roundtrip', () {
      final total = ReceiptPaymentMethodTotal.fromJson({
        'paymentMethod': 'card',
        'count': 2,
        'total': 5000,
      });

      expect(total.paymentMethod, PaymentMethod.card);
      expect(total.count, 2);
      expect(total.total, 5000);
      expect(total.toJson(), {
        'paymentMethod': 'card',
        'count': 2,
        'total': 5000,
      });
    });
  });

  group('ReceiptQueryParams', () {
    test('toMap stringifica booleanos/enteros y omite nulls', () {
      const params = ReceiptQueryParams(
        clientId: 'client-1',
        paymentMethod: 'cash',
        isMixedPayment: false,
        startDate: 1000,
        endDate: 2000,
        excludeCancelled: true,
        limit: 10,
        offset: 20,
      );

      expect(params.toMap(), {
        'clientId': 'client-1',
        'paymentMethod': 'cash',
        'isMixedPayment': 'false',
        'startDate': '1000',
        'endDate': '2000',
        'excludeCancelled': 'true',
        'limit': '10',
        'offset': '20',
      });
    });

    test('toMap vacío cuando no hay filtros', () {
      expect(const ReceiptQueryParams().toMap(), isEmpty);
    });
  });
}
