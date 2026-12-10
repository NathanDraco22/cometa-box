import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('InvoiceCancellationRequest models & QueryParams', () {
    test('CreateInvoiceCancellationRequest.toJson serializa correctamente', () {
      const create = CreateInvoiceCancellationRequest(
        invoiceId: 'inv-1',
        reason: 'Error en cliente',
        requestedBy: UserInfo(id: 'u-1', username: 'ana', fullName: 'Ana'),
      );

      expect(create.toJson(), {
        'invoiceId': 'inv-1',
        'reason': 'Error en cliente',
        'requestedBy': {'id': 'u-1', 'username': 'ana', 'fullName': 'Ana'},
      });

      const minimal = CreateInvoiceCancellationRequest(
        invoiceId: 'inv-2',
        reason: 'Duplicada',
      );
      expect(minimal.toJson(), {'invoiceId': 'inv-2', 'reason': 'Duplicada'});
    });

    test('Approve/Reject bodies serializan reviewNotes', () {
      const approve = ApproveCancellationRequestBody(reviewNotes: 'OK');
      expect(approve.toJson(), {'reviewNotes': 'OK'});

      const reject = RejectCancellationRequestBody(reviewNotes: 'No procede');
      expect(reject.toJson(), {'reviewNotes': 'No procede'});
    });

    test('InvoiceCancellationRequestInDb hace roundtrip completo', () {
      final raw = {
        'id': 'req-1',
        'docNumber': 'ANF-000001',
        'branchId': 'BRANCH-1',
        'invoiceId': 'inv-1',
        'invoiceDocNumber': 'FAC-000001',
        'invoiceTotal': 1500,
        'invoicePaymentType': PaymentType.cash,
        'invoiceStatus': InvoiceStatus.completed,
        'clientId': 'cli-1',
        'clientInfo': {
          'id': 'cli-1',
          'fullName': 'María',
          'phone': '555',
          'email': 'maria@example.com',
        },
        'reason': 'Error en monto',
        'requestedBy': {'id': 'u-1', 'username': 'ana', 'fullName': 'Ana'},
        'status': CancellationRequestStatus.approved,
        'reviewedBy': {'id': 'u-2', 'username': 'adm', 'fullName': 'Admin'},
        'reviewedAt': 2000,
        'reviewNotes': 'Aprobado',
        'searchPrefixes': ['anf', 'ANF-000001'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
      };

      final model = InvoiceCancellationRequestInDb.fromJson(raw);
      expect(model.id, 'req-1');
      expect(model.docNumber, 'ANF-000001');
      expect(model.invoiceTotal, 1500);
      expect(model.isPending, isFalse);
      expect(model.reviewedBy?.username, 'adm');
      expect(model.toJson(), raw);
    });

    test('InvoiceCancellationRequestQueryParams.toMap omite nulos', () {
      const params = InvoiceCancellationRequestQueryParams(
        branchId: 'BRANCH-1',
        status: CancellationRequestStatus.pending,
        invoiceId: 'inv-1',
        requestedBy: 'u-1',
        startDate: 100,
        endDate: 200,
        offset: 10,
        limit: 25,
      );

      expect(params.toMap(), {
        'branchId': 'BRANCH-1',
        'status': 'pending',
        'invoiceId': 'inv-1',
        'requestedBy': 'u-1',
        'startDate': '100',
        'endDate': '200',
        'offset': '10',
        'limit': '25',
      });

      expect(const InvoiceCancellationRequestQueryParams().toMap(), isEmpty);
    });
  });

  group('ReceiptCancellationRequest models & QueryParams', () {
    test('CreateReceiptCancellationRequest.toJson serializa correctamente', () {
      const create = CreateReceiptCancellationRequest(
        receiptId: 'rec-1',
        reason: 'Recibo duplicado',
      );
      expect(create.toJson(), {
        'receiptId': 'rec-1',
        'reason': 'Recibo duplicado',
      });
    });

    test('ReceiptCancellationRequestInDb hace roundtrip completo', () {
      final raw = {
        'id': 'rreq-1',
        'docNumber': 'ANR-000001',
        'branchId': 'ORIGIN_BRANCH',
        'receiptId': 'rec-1',
        'receiptDocNumber': 'REC-000001',
        'receiptTotal': 800,
        'receiptPaymentMethod': PaymentMethod.transfer,
        'clientId': 'cli-1',
        'clientInfo': {
          'id': 'cli-1',
          'fullName': 'Juan',
          'phone': '123',
          'email': 'juan@example.com',
        },
        'reason': 'Error en método',
        'requestedBy': {'id': 'u-1', 'username': 'ana', 'fullName': 'Ana'},
        'status': CancellationRequestStatus.pending,
        'reviewedBy': null,
        'reviewedAt': null,
        'reviewNotes': null,
        'searchPrefixes': ['anr'],
        'createdAt': 1000,
        'updatedAt': null,
        'isDeleted': false,
      };

      final model = ReceiptCancellationRequestInDb.fromJson(raw);
      expect(model.id, 'rreq-1');
      expect(model.docNumber, 'ANR-000001');
      expect(model.receiptTotal, 800);
      expect(model.isPending, isTrue);
      expect(model.toJson(), raw);
    });

    test('ReceiptCancellationRequestQueryParams.toMap omite nulos', () {
      const params = ReceiptCancellationRequestQueryParams(
        branchId: 'ORIGIN_BRANCH',
        status: CancellationRequestStatus.pending,
        receiptId: 'rec-1',
        requestedBy: 'u-1',
        startDate: 100,
        endDate: 200,
        offset: 0,
        limit: 50,
      );

      expect(params.toMap(), {
        'branchId': 'ORIGIN_BRANCH',
        'status': 'pending',
        'receiptId': 'rec-1',
        'requestedBy': 'u-1',
        'startDate': '100',
        'endDate': '200',
        'offset': '0',
        'limit': '50',
      });

      expect(const ReceiptCancellationRequestQueryParams().toMap(), isEmpty);
    });
  });
}
