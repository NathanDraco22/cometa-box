import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('CreateBranch', () {
    test('toJson serializa campos y defaults', () {
      const branch = CreateBranch(
        name: 'Sucursal Centro',
        idCard: '123456789',
        address: 'Av. Central 100',
        email: 'centro@example.com',
        phone: '555-0100',
      );

      expect(branch.toJson(), {
        'name': 'Sucursal Centro',
        'idCard': '123456789',
        'address': 'Av. Central 100',
        'email': 'centro@example.com',
        'phone': '555-0100',
        'description': '',
        'imageUrl': null,
        'isActive': true,
      });
    });
  });

  group('UpdateBranch', () {
    test('toJson omite campos nulos', () {
      const update = UpdateBranch(name: 'Nuevo Nombre', isActive: false);

      expect(update.toJson(), {'name': 'Nuevo Nombre', 'isActive': false});
      expect(const UpdateBranch().toJson(), isEmpty);
    });
  });

  group('BranchInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final branch = BranchInDb.fromJson({
        'id': 'BR-0001',
        'name': 'Sucursal Norte',
        'idCard': 'RUC-01',
        'address': 'Calle Norte 12',
        'email': 'norte@example.com',
        'phone': '555-0200',
        'description': 'Sede norte',
        'imageUrl': 'https://example.com/logo.png',
        'isActive': true,
        'searchPrefixes': ['BR', 'BR-0001', 'SUCURSAL'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
      });

      expect(branch.id, 'BR-0001');
      expect(branch.name, 'Sucursal Norte');
      expect(branch.idCard, 'RUC-01');
      expect(branch.address, 'Calle Norte 12');
      expect(branch.email, 'norte@example.com');
      expect(branch.phone, '555-0200');
      expect(branch.description, 'Sede norte');
      expect(branch.imageUrl, 'https://example.com/logo.png');
      expect(branch.isActive, isTrue);
      expect(branch.searchPrefixes, ['BR', 'BR-0001', 'SUCURSAL']);
      expect(branch.createdAt, 1000);
      expect(branch.updatedAt, 2000);
      expect(branch.isDeleted, isFalse);

      final json = branch.toJson();
      expect(json['id'], 'BR-0001');
      expect(json['name'], 'Sucursal Norte');
      expect(json['createdAt'], 1000);
      expect(json['updatedAt'], 2000);
      expect(json['isDeleted'], isFalse);
    });

    test('fromJson aplica defaults tolerantes', () {
      final branch = BranchInDb.fromJson({'id': 'ORIGIN_BRANCH'});

      expect(branch.id, 'ORIGIN_BRANCH');
      expect(branch.name, '');
      expect(branch.idCard, '');
      expect(branch.isActive, isTrue);
      expect(branch.searchPrefixes, isEmpty);
      expect(branch.createdAt, 0);
      expect(branch.updatedAt, isNull);
      expect(branch.isDeleted, isFalse);
    });
  });
}
