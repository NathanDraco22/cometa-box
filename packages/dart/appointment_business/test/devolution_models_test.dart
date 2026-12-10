import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

Map<String, dynamic> _saleItemJson({int quantity = 2}) => {
  'product': {'id': 'prod-1', 'name': 'Café', 'productType': 'item'},
  'quantity': quantity,
  'cost': 100,
  'price': 500,
  'subTotal': quantity * 500,
  'total': quantity * 500,
};

void main() {
  group('DevolutionStatus', () {
    test('expone los tres estados del flujo', () {
      expect(DevolutionStatus.values, [
        DevolutionStatus.pending,
        DevolutionStatus.completed,
        DevolutionStatus.cancelled,
      ]);
    });
  });

  group('CreateDevolution / UpdateDevolution', () {
    test('CreateDevolution.toJson solo envía campos de negocio', () {
      final devolution = CreateDevolution(
        clientId: 'client-1',
        originalInvoiceId: 'inv-1',
        returnedItems: [SaleItem.fromJson(_saleItemJson())],
        description: 'Producto dañado',
        status: DevolutionStatus.pending,
      );

      final json = devolution.toJson();
      expect(json.keys, {
        'clientId',
        'originalInvoiceId',
        'branchId',
        'returnedItems',
        'description',
        'status',
      });
      expect(json['returnedItems'], hasLength(1));
      expect(json.containsKey('total'), isFalse);
      expect(json.containsKey('totalCost'), isFalse);
      expect(json.containsKey('docNumber'), isFalse);
    });

    test('UpdateDevolution.toJson solo envía los campos del PATCH', () {
      final update = UpdateDevolution(
        returnedItems: [SaleItem.fromJson(_saleItemJson())],
        description: 'Actualizada',
      );

      final json = update.toJson();
      expect(json.keys, {'returnedItems', 'description'});
      expect(json['returnedItems'], hasLength(1));
      expect(json['description'], 'Actualizada');
      expect(const UpdateDevolution().toJson(), isEmpty);
    });
  });

  group('DevolutionInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final devolution = DevolutionInDb.fromJson({
        'id': 'dev-1',
        'docNumber': 'DEV-000001',
        'clientId': 'client-1',
        'clientInfo': {
          'id': 'client-1',
          'fullName': 'María López',
          'phone': '555',
          'email': 'maria@example.com',
        },
        'originalInvoiceId': 'inv-1',
        'originalInvoiceDocNumber': 'FAC-000001',
        'returnedItems': [_saleItemJson()],
        'description': 'Producto dañado',
        'status': 'completed',
        'totalCost': 200,
        'total': 1000,
        'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'completedAt': 3000,
        'completedBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'cancelledAt': null,
        'cancelledBy': null,
        'cancellationReason': null,
        'searchPrefixes': ['DEV', 'FAC'],
        'createdAt': 1000,
        'updatedAt': 3000,
        'isDeleted': false,
      });

      expect(devolution.id, 'dev-1');
      expect(devolution.docNumber, 'DEV-000001');
      expect(devolution.clientInfo.fullName, 'María López');
      expect(devolution.originalInvoiceDocNumber, 'FAC-000001');
      expect(devolution.returnedItems.single.quantity, 2);
      expect(devolution.totalCost, 200);
      expect(devolution.completedBy!.username, 'ana');
      expect(devolution.isCancelled, isFalse);

      final json = devolution.toJson();
      expect(json['id'], 'dev-1');
      expect(json['clientInfo'], isA<Map<String, dynamic>>());
      expect(json['createdBy'], isA<Map<String, dynamic>>());
      expect(json['returnedItems'], hasLength(1));
      expect(json['searchPrefixes'], ['DEV', 'FAC']);
    });

    test('fromJson aplica defaults y detecta canceladas', () {
      final devolution = DevolutionInDb.fromJson({
        'id': 'dev-2',
        'clientId': 'client-1',
        'originalInvoiceId': 'inv-1',
        'status': DevolutionStatus.cancelled,
        'cancelledAt': 4000,
      });

      expect(devolution.docNumber, '');
      expect(devolution.returnedItems, isEmpty);
      expect(devolution.total, 0);
      expect(devolution.isCancelled, isTrue);
    });
  });

  group('DevolutionQueryParams', () {
    test('toMap stringifica booleanos/enteros y omite nulls', () {
      const params = DevolutionQueryParams(
        clientId: 'client-1',
        originalInvoiceId: 'inv-1',
        status: 'pending',
        startDate: 1000,
        endDate: 2000,
        excludeCancelled: false,
        limit: 5,
        offset: 10,
      );

      expect(params.toMap(), {
        'clientId': 'client-1',
        'originalInvoiceId': 'inv-1',
        'status': 'pending',
        'startDate': '1000',
        'endDate': '2000',
        'excludeCancelled': 'false',
        'limit': '5',
        'offset': '10',
      });
    });

    test('toMap vacío cuando no hay filtros', () {
      expect(const DevolutionQueryParams().toMap(), isEmpty);
    });
  });
}
