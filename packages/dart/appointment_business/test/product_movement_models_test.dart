import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('ProductMovementType & ProductMovementSubType', () {
    test('roundtrip de tipos y subtipos', () {
      expect(ProductMovementType.movementIn.apiValue, 'in');
      expect(ProductMovementType.movementOut.apiValue, 'out');
      expect(ProductMovementType.fromJson('in'), ProductMovementType.movementIn);
      expect(
        ProductMovementType.fromJson('out'),
        ProductMovementType.movementOut,
      );

      expect(
        ProductMovementSubType.invoiceCancellation.apiValue,
        'invoice_cancellation',
      );
      expect(
        ProductMovementSubType.fromJson('invoice_cancellation'),
        ProductMovementSubType.invoiceCancellation,
      );
      expect(
        ProductMovementSubType.fromJson('devolution_cancellation'),
        ProductMovementSubType.devolutionCancellation,
      );
    });
  });

  group('ProductMovementInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final movement = ProductMovementInDb.fromJson({
        'id': 'pm-1',
        'branchId': 'BR-0001',
        'documentId': 'FAC-0001',
        'productId': 'prod-1',
        'productName': 'Shampoo',
        'type': 'out',
        'subType': 'invoice',
        'quantity': 3,
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
      });

      expect(movement.id, 'pm-1');
      expect(movement.branchId, 'BR-0001');
      expect(movement.documentId, 'FAC-0001');
      expect(movement.productId, 'prod-1');
      expect(movement.productName, 'Shampoo');
      expect(movement.type, ProductMovementType.movementOut);
      expect(movement.subType, ProductMovementSubType.invoice);
      expect(movement.quantity, 3);
      expect(movement.createdAt, 1000);
      expect(movement.updatedAt, 2000);
      expect(movement.isDeleted, isFalse);

      expect(movement.toJson(), {
        'id': 'pm-1',
        'branchId': 'BR-0001',
        'documentId': 'FAC-0001',
        'productId': 'prod-1',
        'productName': 'Shampoo',
        'type': 'out',
        'subType': 'invoice',
        'quantity': 3,
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
      });
    });

    test('fromJson aplica defaults tolerantes', () {
      final movement = ProductMovementInDb.fromJson({'id': 'pm-2'});

      expect(movement.branchId, 'ORIGIN_BRANCH');
      expect(movement.documentId, isNull);
      expect(movement.productId, '');
      expect(movement.type, ProductMovementType.movementIn);
      expect(movement.subType, ProductMovementSubType.add);
      expect(movement.quantity, 0);
    });
  });

  group('ProductMovementQueryParams', () {
    test('toMap serializa filtros y omite nulls', () {
      const params = ProductMovementQueryParams(
        branchId: 'BR-0001',
        productId: 'prod-1',
        documentId: 'FAC-0001',
        type: 'out',
        subType: 'invoice',
        startDate: 1000,
        endDate: 2000,
        limit: 10,
        offset: 5,
      );

      expect(params.toMap(), {
        'branchId': 'BR-0001',
        'productId': 'prod-1',
        'documentId': 'FAC-0001',
        'type': 'out',
        'subType': 'invoice',
        'startDate': '1000',
        'endDate': '2000',
        'limit': '10',
        'offset': '5',
      });
      expect(const ProductMovementQueryParams().toMap(), isEmpty);
    });
  });
}
