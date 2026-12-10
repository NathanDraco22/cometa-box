import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('CashMovementType', () {
    test('roundtrip de los valores del contrato', () {
      expect(CashMovementType.cashIn.apiValue, 'in');
      expect(CashMovementType.cashOut.apiValue, 'out');
      expect(CashMovementType.fromJson('in'), CashMovementType.cashIn);
      expect(CashMovementType.fromJson('out'), CashMovementType.cashOut);
      expect(CashMovementType.fromJson(' OUT '), CashMovementType.cashOut);
      expect(CashMovementType.fromJson('cashOut'), CashMovementType.cashOut);
    });

    test('valores desconocidos o nulos caen en el fallback', () {
      expect(CashMovementType.fromJson(null), CashMovementType.cashIn);
      expect(CashMovementType.fromJson('weird'), CashMovementType.cashIn);
      expect(
        CashMovementType.fromJson('weird', fallback: CashMovementType.cashOut),
        CashMovementType.cashOut,
      );
    });
  });

  group('BaseCashMovement', () {
    test('toJson incluye los cinco campos del contrato', () {
      const movement = BaseCashMovement(
        docNumber: 'MOV-000001',
        type: CashMovementType.cashOut,
        amount: 2500,
        reason: 'Compra de insumos',
        createdBy: UserInfo(id: 'user-1', username: 'ana', fullName: 'Ana'),
      );

      expect(movement.toJson(), {
        'branchId': 'ORIGIN_BRANCH',
        'docNumber': 'MOV-000001',
        'type': 'out',
        'amount': 2500,
        'reason': 'Compra de insumos',
        'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
      });
    });

    test('defaults defensivos', () {
      const movement = BaseCashMovement();

      expect(movement.docNumber, '');
      expect(movement.type, CashMovementType.cashIn);
      expect(movement.amount, 0);
      expect(movement.reason, '');
      expect(movement.createdBy.id, '');
    });
  });

  group('CreateCashMovement', () {
    test('toJson solo envía type, amount y reason', () {
      const movement = CreateCashMovement(
        type: CashMovementType.cashIn,
        amount: 1000,
        reason: 'Cobro',
      );

      final json = movement.toJson();
      expect(json, {
        'branchId': 'ORIGIN_BRANCH',
        'type': 'in',
        'amount': 1000,
        'reason': 'Cobro',
      });
      expect(json.containsKey('createdBy'), isFalse);
      expect(json.containsKey('docNumber'), isFalse);
    });
  });

  group('UpdateCashMovement', () {
    test('toJson solo incluye reason cuando se proporciona', () {
      expect(const UpdateCashMovement().toJson(), isEmpty);
      expect(const UpdateCashMovement(reason: 'Corrección').toJson(), {
        'reason': 'Corrección',
      });
    });
  });

  group('CashMovementInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final movement = CashMovementInDb.fromJson({
        'id': 'cm-1',
        'docNumber': 'MOV-000001',
        'type': 'out',
        'amount': 1500,
        'reason': 'Retiro',
        'createdBy': {'id': 'user-1', 'username': 'ana', 'fullName': 'Ana'},
        'searchPrefixes': ['MOV', 'MOV-000001'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
        'deletedAt': null,
      });

      expect(movement.id, 'cm-1');
      expect(movement.docNumber, 'MOV-000001');
      expect(movement.type, CashMovementType.cashOut);
      expect(movement.amount, 1500);
      expect(movement.reason, 'Retiro');
      expect(movement.createdBy.username, 'ana');
      expect(movement.searchPrefixes, ['MOV', 'MOV-000001']);
      expect(movement.createdAt, 1000);
      expect(movement.updatedAt, 2000);
      expect(movement.isDeleted, isFalse);
      expect(movement.deletedAt, isNull);

      final json = movement.toJson();
      expect(json['id'], 'cm-1');
      expect(json['docNumber'], 'MOV-000001');
      expect(json['type'], 'out');
      expect(json['amount'], 1500);
      expect(json['reason'], 'Retiro');
      expect(json['createdBy'], isA<Map<String, dynamic>>());
      expect(json['searchPrefixes'], ['MOV', 'MOV-000001']);
      expect(json['createdAt'], 1000);
      expect(json['updatedAt'], 2000);
      expect(json['isDeleted'], isFalse);
      expect(json.containsKey('deletedAt'), isTrue);
    });

    test('fromJson aplica defaults tolerantes', () {
      final movement = CashMovementInDb.fromJson({'id': 'cm-2'});

      expect(movement.docNumber, '');
      expect(movement.type, CashMovementType.cashIn);
      expect(movement.amount, 0);
      expect(movement.reason, '');
      expect(movement.createdBy.id, '');
      expect(movement.searchPrefixes, isEmpty);
      expect(movement.createdAt, 0);
      expect(movement.updatedAt, isNull);
      expect(movement.isDeleted, isFalse);
      expect(movement.deletedAt, isNull);
    });

    test('copyWith reemplaza solo los campos indicados', () {
      const original = CashMovementInDb(
        id: 'cm-1',
        type: CashMovementType.cashIn,
        amount: 1000,
        reason: 'Cobro',
      );

      final updated = original.copyWith(
        reason: 'Cobro corregido',
        amount: 1200,
      );

      expect(updated.id, 'cm-1');
      expect(updated.type, CashMovementType.cashIn);
      expect(updated.amount, 1200);
      expect(updated.reason, 'Cobro corregido');
    });
  });

  group('CashMovementTotals', () {
    test('fromJson/toJson hace roundtrip', () {
      final totals = CashMovementTotals.fromJson({
        'totalIn': 5000,
        'totalOut': 2000,
        'netBalance': 3000,
        'countIn': 3,
        'countOut': 2,
        'count': 5,
      });

      expect(totals.totalIn, 5000);
      expect(totals.totalOut, 2000);
      expect(totals.netBalance, 3000);
      expect(totals.countIn, 3);
      expect(totals.countOut, 2);
      expect(totals.count, 5);
      expect(totals.toJson(), {
        'totalIn': 5000,
        'totalOut': 2000,
        'netBalance': 3000,
        'countIn': 3,
        'countOut': 2,
        'count': 5,
      });
    });

    test('fromJson aplica defaults tolerantes', () {
      final totals = CashMovementTotals.fromJson({});

      expect(totals.totalIn, 0);
      expect(totals.totalOut, 0);
      expect(totals.netBalance, 0);
      expect(totals.countIn, 0);
      expect(totals.countOut, 0);
      expect(totals.count, 0);
    });
  });

  group('CashMovementQueryParams', () {
    test('toMap stringifica enteros y omite nulls', () {
      const params = CashMovementQueryParams(
        type: 'out',
        createdBy: 'user-1',
        startDate: 1000,
        endDate: 2000,
        limit: 10,
        offset: 20,
      );

      expect(params.toMap(), {
        'type': 'out',
        'createdBy': 'user-1',
        'startDate': '1000',
        'endDate': '2000',
        'limit': '10',
        'offset': '20',
      });
    });

    test('toMap vacío cuando no hay filtros', () {
      expect(const CashMovementQueryParams().toMap(), isEmpty);
    });
  });
}
