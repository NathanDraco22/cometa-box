import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('CashMovementPolicy.validateCreation', () {
    test('deniega cuando el módulo de facturación está apagado', () {
      final decision = CashMovementPolicy.validateCreation(
        billingEnabled: false,
        amount: 1000,
        reason: 'Cobro',
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'BILLING_MODULE_DISABLED');
      expect(decision.reason, 'El módulo de facturación está deshabilitado.');
    });

    test('exige un monto mayor a cero', () {
      for (final amount in [0, -1]) {
        final decision = CashMovementPolicy.validateCreation(
          billingEnabled: true,
          amount: amount,
          reason: 'Cobro',
        );

        expect(
          decision.code,
          'CASH_MOVEMENT_INVALID_AMOUNT',
          reason: '$amount',
        );
        expect(
          decision.reason,
          'El monto del movimiento de caja debe ser mayor a cero.',
        );
      }
    });

    test('exige una razón no vacía (incluye solo espacios)', () {
      for (final reason in ['', '   ', '\t\n']) {
        final decision = CashMovementPolicy.validateCreation(
          billingEnabled: true,
          amount: 1000,
          reason: reason,
        );

        expect(decision.code, 'CASH_MOVEMENT_EMPTY_REASON', reason: reason);
        expect(
          decision.reason,
          'La razón del movimiento de caja es obligatoria.',
        );
      }
    });

    test('permite un movimiento válido', () {
      final decision = CashMovementPolicy.validateCreation(
        billingEnabled: true,
        amount: 1000,
        reason: '  Cobro  ',
      );

      expect(decision.allowed, isTrue);
      expect(decision.code, isNull);
      expect(decision.reason, isNull);
    });
  });

  group('CashMovementPolicy.canModifyOrDelete', () {
    test('exige un usuario autenticado', () {
      for (final authUserId in [null, '', '   ']) {
        final decision = CashMovementPolicy.canModifyOrDelete(
          authUserId: authUserId,
          authUserRole: 'admin',
          createdById: 'user-1',
        );

        expect(
          decision.code,
          'CASH_MOVEMENT_AUTH_REQUIRED',
          reason: authUserId,
        );
        expect(
          decision.reason,
          'Se requiere un usuario autenticado para operar sobre el movimiento de caja.',
        );
      }
    });

    test('permite al creador del movimiento', () {
      final decision = CashMovementPolicy.canModifyOrDelete(
        authUserId: 'user-1',
        authUserRole: 'staff',
        createdById: 'user-1',
      );

      expect(decision.allowed, isTrue);
    });

    test('permite a un administrador aunque no sea el creador', () {
      final decision = CashMovementPolicy.canModifyOrDelete(
        authUserId: 'user-2',
        authUserRole: 'admin',
        createdById: 'user-1',
      );

      expect(decision.allowed, isTrue);
    });

    test('deniega a otro usuario que no es administrador', () {
      final decision = CashMovementPolicy.canModifyOrDelete(
        authUserId: 'user-2',
        authUserRole: 'staff',
        createdById: 'user-1',
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'CASH_MOVEMENT_FORBIDDEN');
      expect(
        decision.reason,
        'Solo el creador del movimiento o un administrador puede modificarlo o anularlo.',
      );
    });
  });
}
