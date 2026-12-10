import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('UserPolicy', () {
    test('admin usable puede gestionar cualquier cita', () {
      final policy = UserPolicy(userId: 'u1', role: 'admin', accessLevel: 10);

      expect(policy.canManageAllAppointments(), isTrue);
      expect(policy.canModifyAppointment('otro').allowed, isTrue);
    });

    test('accessLevel >= 100 puede gestionar cualquier cita', () {
      final policy = UserPolicy(userId: 'u1', role: 'staff', accessLevel: 100);

      expect(policy.canManageAllAppointments(), isTrue);
    });

    test('staff con bajo acceso solo modifica sus citas', () {
      final own = UserPolicy(userId: 'u1', role: 'staff', accessLevel: 10);
      expect(own.canManageAllAppointments(), isFalse);
      expect(own.canModifyAppointment('u1').allowed, isTrue);

      final other = own.canModifyAppointment('u2');
      expect(other.allowed, isFalse);
      expect(other.code, 'APPOINTMENT_NOT_ASSIGNED');
    });

    test('usuario eliminado o inactivo no es usable', () {
      final deleted = UserPolicy(
        userId: 'u1',
        role: 'admin',
        accessLevel: 100,
        isDeleted: true,
      );
      expect(deleted.isUsable, isFalse);
      expect(deleted.canManageAllAppointments(), isFalse);

      final decision = deleted.canModifyAppointment('u1');
      expect(decision.allowed, isFalse);
      expect(decision.code, 'USER_DELETED');

      final inactive = UserPolicy(
        userId: 'u1',
        role: 'staff',
        accessLevel: 10,
        isActive: false,
      );
      expect(inactive.canManageAllAppointments(), isFalse);
      expect(inactive.canModifyAppointment('u1').code, 'USER_INACTIVE');
    });

    test('canReceiveAppointments exige bandera y vigencia', () {
      final enabled = UserPolicy(
        userId: 'u1',
        role: 'staff',
        accessLevel: 10,
        canReceiveAppointments: true,
      );
      expect(enabled.canReceiveAppointments(), isTrue);

      final inactive = UserPolicy(
        userId: 'u1',
        role: 'staff',
        accessLevel: 10,
        canReceiveAppointments: true,
        isActive: false,
      );
      expect(inactive.canReceiveAppointments(), isFalse);
    });
  });

  group('AppointmentPolicy', () {
    AppointmentPolicy build({
      String status = 'scheduled',
      String? rrule,
      bool isDeleted = false,
      bool isRecurrenceException = false,
    }) {
      return AppointmentPolicy(
        status: status,
        startAt: 1000,
        endAt: 2000,
        rrule: rrule,
        isDeleted: isDeleted,
        isRecurrenceException: isRecurrenceException,
      );
    }

    test('validateTimeRange', () {
      final policy = build();
      expect(policy.validateTimeRange(1000, 2000).allowed, isTrue);
      expect(policy.validateTimeRange(2000, 2000).allowed, isFalse);
      expect(policy.validateTimeRange(3000, 2000).code, 'INVALID_TIME_RANGE');
    });

    test('validateRrule básico', () {
      final policy = build();
      expect(policy.validateRrule(null).allowed, isTrue);
      expect(policy.validateRrule('FREQ=WEEKLY;COUNT=4').allowed, isTrue);
      expect(policy.validateRrule('RRULE:FREQ=DAILY').allowed, isTrue);
      expect(policy.validateRrule('').allowed, isFalse);
      expect(policy.validateRrule('WEEKLY').allowed, isFalse);
      expect(policy.validateRrule('FREQ=NOW').code, 'INVALID_RRULE');
    });

    test('recurrencia y excepciones', () {
      expect(build().isRecurring(), isFalse);
      expect(build(rrule: '  ').isRecurring(), isFalse);
      expect(build(rrule: 'FREQ=DAILY').isRecurring(), isTrue);
      expect(
        build(isRecurrenceException: true).isExceptionOccurrence(),
        isTrue,
      );
    });

    test('isActiveForOverlap solo scheduled/confirmed no eliminadas', () {
      expect(build(status: 'scheduled').isActiveForOverlap(), isTrue);
      expect(build(status: 'confirmed').isActiveForOverlap(), isTrue);
      expect(build(status: 'completed').isActiveForOverlap(), isFalse);
      expect(build(status: 'cancelled').isActiveForOverlap(), isFalse);
      expect(build(isDeleted: true).isActiveForOverlap(), isFalse);
    });

    test('hasOverlap usa intersección semiabierta', () {
      final policy = build();
      final existing = [(1000, 2000), (3000, 4000)];

      expect(
        policy.hasOverlap(
          candidateStart: 500,
          candidateEnd: 1000,
          existingRanges: existing,
        ),
        isFalse,
      );
      expect(
        policy.hasOverlap(
          candidateStart: 1900,
          candidateEnd: 2100,
          existingRanges: existing,
        ),
        isTrue,
      );
      expect(
        policy.hasOverlap(
          candidateStart: 2000,
          candidateEnd: 3000,
          existingRanges: existing,
        ),
        isFalse,
      );
      expect(
        policy.hasOverlap(
          candidateStart: 3500,
          candidateEnd: 3600,
          existingRanges: existing,
        ),
        isTrue,
      );
    });

    test('canTransitionStatus replica la tabla del backend', () {
      expect(
        build(status: 'scheduled').canTransitionStatus('confirmed').allowed,
        isTrue,
      );
      expect(
        build(status: 'scheduled').canTransitionStatus('cancelled').allowed,
        isTrue,
      );
      expect(
        build(status: 'confirmed').canTransitionStatus('completed').allowed,
        isTrue,
      );

      final invalid = build(status: 'scheduled')
          .canTransitionStatus('completed');
      expect(invalid.allowed, isFalse);
      expect(invalid.code, 'INVALID_STATUS_TRANSITION');

      final terminal = build(status: 'completed')
          .canTransitionStatus('confirmed');
      expect(terminal.allowed, isFalse);
      expect(terminal.code, 'TERMINAL_STATUS');

      final unknown = build(status: 'weird').canTransitionStatus('confirmed');
      expect(unknown.allowed, isFalse);
      expect(unknown.code, 'INVALID_STATUS_TRANSITION');
    });
  });

  group('AppointmentRequestPolicy', () {
    test('solo pending puede aprobarse y rechazarse', () {
      const pending = AppointmentRequestPolicy(status: 'pending');
      expect(pending.canApprove().allowed, isTrue);
      expect(pending.canReject().allowed, isTrue);

      for (final status in ['approved', 'rejected', 'cancelled']) {
        final policy = AppointmentRequestPolicy(status: status);
        final approve = policy.canApprove();
        final reject = policy.canReject();

        expect(approve.allowed, isFalse, reason: status);
        expect(approve.code, 'REQUEST_NOT_PENDING', reason: status);
        expect(reject.allowed, isFalse, reason: status);
        expect(reject.code, 'REQUEST_NOT_PENDING', reason: status);
      }
    });
  });
}
