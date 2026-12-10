import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('UserQueryParams', () {
    test('vacío produce un mapa vacío', () {
      expect(const UserQueryParams().toMap(), isEmpty);
    });

    test('serializa search, limit y offset como strings', () {
      final map = const UserQueryParams(
        search: 'ana',
        limit: 25,
        offset: 50,
      ).toMap();

      expect(map, {'search': 'ana', 'limit': '25', 'offset': '50'});
      expect(map.values, everyElement(isA<String>()));
    });
  });

  group('ClientQueryParams', () {
    test('vacío produce un mapa vacío', () {
      expect(const ClientQueryParams().toMap(), isEmpty);
    });

    test('serializa search, limit y offset omitiendo nulls', () {
      expect(const ClientQueryParams(search: 'mar').toMap(), {'search': 'mar'});
      expect(const ClientQueryParams(limit: 10, offset: 0).toMap(), {
        'limit': '10',
        'offset': '0',
      });
    });
  });

  group('AppointmentQueryParams', () {
    test('vacío produce un mapa vacío', () {
      expect(const AppointmentQueryParams().toMap(), isEmpty);
    });

    test('serializa todos los filtros', () {
      final map = const AppointmentQueryParams(
        search: 'consulta',
        startFrom: 1000,
        startTo: 2000,
        expandRecurrence: true,
        assignedUserId: 'user-1',
        status: 'scheduled',
        limit: 20,
        offset: 40,
      ).toMap();

      expect(map, {
        'search': 'consulta',
        'startFrom': '1000',
        'startTo': '2000',
        'expandRecurrence': 'true',
        'assignedUserId': 'user-1',
        'status': 'scheduled',
        'limit': '20',
        'offset': '40',
      });
    });

    test('conserva startFrom/startTo negativos (fechas pre-1970)', () {
      final map = const AppointmentQueryParams(
        startFrom: -20131200000,
        startTo: -20127600000,
      ).toMap();

      expect(map, {'startFrom': '-20131200000', 'startTo': '-20127600000'});
    });

    test('expandRecurrence=false se envía como string', () {
      expect(const AppointmentQueryParams(expandRecurrence: false).toMap(), {
        'expandRecurrence': 'false',
      });
    });
  });

  group('AppointmentRequestQueryParams', () {
    test('vacío produce un mapa vacío', () {
      expect(const AppointmentRequestQueryParams().toMap(), isEmpty);
    });

    test('serializa search, status, limit y offset', () {
      final map = const AppointmentRequestQueryParams(
        search: 'carlos',
        status: 'pending',
        limit: 5,
        offset: 10,
      ).toMap();

      expect(map, {
        'search': 'carlos',
        'status': 'pending',
        'limit': '5',
        'offset': '10',
      });
    });
  });

  group('ProductQueryParams', () {
    test('vacío produce un mapa vacío', () {
      expect(const ProductQueryParams().toMap(), isEmpty);
    });

    test('serializa filtros, booleanos y paginación', () {
      final map = const ProductQueryParams(
        productType: 'item',
        onlyInventory: true,
        isActive: false,
        categoryName: 'Cremas',
        limit: 15,
        offset: 30,
      ).toMap();

      expect(map, {
        'productType': 'item',
        'onlyInventory': 'true',
        'isActive': 'false',
        'categoryName': 'Cremas',
        'limit': '15',
        'offset': '30',
      });
    });
  });

  group('branchId / defaultBranchId en QueryParams', () {
    test('serializa branchId en los query params operativos', () {
      expect(
        const AppointmentQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const AppointmentRequestQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const InvoiceQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const ReceiptQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const DevolutionQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const CashMovementQueryParams(branchId: 'BR-0001').toMap(),
        {'branchId': 'BR-0001'},
      );
      expect(
        const UserQueryParams(defaultBranchId: 'BR-0001').toMap(),
        {'defaultBranchId': 'BR-0001'},
      );
    });
  });
}
