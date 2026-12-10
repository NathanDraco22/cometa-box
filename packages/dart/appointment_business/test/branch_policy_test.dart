import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('BranchPolicy.isOriginBranch', () {
    test('retorna true solo para ORIGIN_BRANCH', () {
      expect(BranchPolicy.isOriginBranch('ORIGIN_BRANCH'), isTrue);
      expect(BranchPolicy.isOriginBranch('BR-0001'), isFalse);
      expect(BranchPolicy.isOriginBranch(''), isFalse);
    });
  });

  group('BranchPolicy.canDelete', () {
    test('deniega eliminar ORIGIN_BRANCH', () {
      final decision = BranchPolicy.canDelete('ORIGIN_BRANCH');

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'ORIGIN_BRANCH_CANNOT_DELETE');
      expect(
        decision.reason,
        'No se puede eliminar la sucursal principal por defecto.',
      );
    });

    test('permite eliminar otras sucursales', () {
      final decision = BranchPolicy.canDelete('BR-0001');

      expect(decision.allowed, isTrue);
      expect(decision.code, isNull);
    });
  });

  group('BranchPolicy.canDeactivate', () {
    test('deniega desactivar ORIGIN_BRANCH', () {
      final decision = BranchPolicy.canDeactivate('ORIGIN_BRANCH');

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'ORIGIN_BRANCH_CANNOT_DEACTIVATE');
      expect(
        decision.reason,
        'No se puede desactivar la sucursal principal por defecto.',
      );
    });

    test('permite desactivar otras sucursales', () {
      final decision = BranchPolicy.canDeactivate('BR-0002');

      expect(decision.allowed, isTrue);
      expect(decision.code, isNull);
    });
  });

  group('BranchPolicy.validateBranchMatch', () {
    test('permite cuando ambos branchId coinciden', () {
      final decision = BranchPolicy.validateBranchMatch(
        documentBranchId: 'BR-0001',
        relatedBranchId: 'BR-0001',
      );

      expect(decision.allowed, isTrue);
      expect(decision.code, isNull);
    });

    test('deniega cuando los branchId son distintos', () {
      final decision = BranchPolicy.validateBranchMatch(
        documentBranchId: 'BR-0001',
        relatedBranchId: 'ORIGIN_BRANCH',
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'BRANCH_MISMATCH');
      expect(
        decision.reason,
        'El documento pertenece a una sucursal distinta a la entidad relacionada.',
      );
    });
  });
}
