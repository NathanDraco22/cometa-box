import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('PolicyDecision', () {
    test('allow no expone código ni motivo', () {
      const decision = PolicyDecision.allow();

      expect(decision.allowed, isTrue);
      expect(decision.isDenied, isFalse);
      expect(decision.code, isNull);
      expect(decision.reason, isNull);
      expect(decision.toString(), 'PolicyDecision.allowed');
    });

    test('deny conserva código y motivo estable', () {
      const decision = PolicyDecision.deny(
        code: 'SOME_CODE',
        reason: 'Motivo legible',
      );

      expect(decision.allowed, isFalse);
      expect(decision.isDenied, isTrue);
      expect(decision.code, 'SOME_CODE');
      expect(decision.reason, 'Motivo legible');
      expect(decision.toString(), contains('SOME_CODE'));
      expect(decision.toString(), contains('Motivo legible'));
    });
  });

  group('UserPolicy', () {
    test('admin o accessLevel >= 100 gestionan cualquier cita', () {
      final admin = UserPolicy(
        userId: 'u1',
        role: UserRole.admin,
        accessLevel: 10,
      );
      final highAccess = UserPolicy(
        userId: 'u2',
        role: UserRole.staff,
        accessLevel: 100,
      );

      expect(admin.canManageAllAppointments(), isTrue);
      expect(admin.canModifyAppointment('ajeno').allowed, isTrue);
      expect(highAccess.canManageAllAppointments(), isTrue);
      expect(highAccess.canModifyAppointment('ajeno').allowed, isTrue);
    });

    test('staff con accessLevel < 100 solo modifica citas propias', () {
      final staff = UserPolicy(
        userId: 'u1',
        role: UserRole.staff,
        accessLevel: 99,
      );

      expect(staff.canManageAllAppointments(), isFalse);
      expect(staff.canModifyAppointment('u1').allowed, isTrue);

      final denied = staff.canModifyAppointment('u2');
      expect(denied.allowed, isFalse);
      expect(denied.code, 'APPOINTMENT_NOT_ASSIGNED');
    });

    test('usuario eliminado se deniega con USER_DELETED', () {
      final deleted = UserPolicy(
        userId: 'u1',
        role: UserRole.admin,
        accessLevel: 100,
        isDeleted: true,
      );

      expect(deleted.isUsable, isFalse);
      expect(deleted.canManageAllAppointments(), isFalse);
      expect(deleted.canReceiveAppointments(), isFalse);

      final decision = deleted.canModifyAppointment('u1');
      expect(decision.allowed, isFalse);
      expect(decision.code, 'USER_DELETED');
    });

    test('usuario inactivo se deniega con USER_INACTIVE', () {
      final inactive = UserPolicy(
        userId: 'u1',
        role: UserRole.admin,
        accessLevel: 100,
        isActive: false,
      );

      expect(inactive.isUsable, isFalse);
      expect(inactive.canManageAllAppointments(), isFalse);
      expect(inactive.canReceiveAppointments(), isFalse);

      final decision = inactive.canModifyAppointment('u1');
      expect(decision.allowed, isFalse);
      expect(decision.code, 'USER_INACTIVE');
    });

    test('canReceiveAppointments exige bandera y vigencia', () {
      expect(
        UserPolicy(
          userId: 'u1',
          role: UserRole.staff,
          accessLevel: 10,
          canReceiveAppointments: true,
        ).canReceiveAppointments(),
        isTrue,
      );
      expect(
        UserPolicy(
          userId: 'u1',
          role: UserRole.staff,
          accessLevel: 10,
          canReceiveAppointments: false,
        ).canReceiveAppointments(),
        isFalse,
      );
      expect(
        UserPolicy(
          userId: 'u1',
          role: UserRole.staff,
          accessLevel: 10,
          canReceiveAppointments: true,
          isDeleted: true,
        ).canReceiveAppointments(),
        isFalse,
      );
    });
  });

  group('AppointmentPolicy', () {
    AppointmentPolicy build({
      String status = AppointmentStatus.scheduled,
      int startAt = 1000,
      int endAt = 2000,
      String? rrule,
      bool isDeleted = false,
      bool isRecurrenceException = false,
    }) {
      return AppointmentPolicy(
        status: status,
        startAt: startAt,
        endAt: endAt,
        rrule: rrule,
        isDeleted: isDeleted,
        isRecurrenceException: isRecurrenceException,
      );
    }

    test('validateTimeRange rechaza fin <= inicio, incluso negativos', () {
      final policy = build();

      expect(policy.validateTimeRange(1000, 2000).allowed, isTrue);
      expect(
        policy.validateTimeRange(-20131200000, -20127600000).allowed,
        isTrue,
      );
      expect(policy.validateTimeRange(2000, 2000).code, 'INVALID_TIME_RANGE');
      expect(policy.validateTimeRange(3000, 2000).code, 'INVALID_TIME_RANGE');
      expect(policy.validateTimeRange(-1000, -2000).code, 'INVALID_TIME_RANGE');
    });

    test('validateRrule acepta reglas iCalendar válidas', () {
      final policy = build();

      expect(policy.validateRrule(null).allowed, isTrue);
      expect(policy.validateRrule('FREQ=WEEKLY;COUNT=4').allowed, isTrue);
      expect(policy.validateRrule('RRULE:FREQ=DAILY').allowed, isTrue);
      expect(policy.validateRrule('freq=monthly;interval=2').allowed, isTrue);
      expect(policy.validateRrule('FREQ=YEARLY;BYMONTH=12').allowed, isTrue);
    });

    test('validateRrule rechaza reglas inválidas con INVALID_RRULE', () {
      final policy = build();
      final invalid = [
        '',
        '   ',
        'RRULE:',
        'WEEKLY',
        'FREQ=',
        'FREQ',
        '=WEEKLY',
        'FREQ=NOW',
        'FREQ=WEEKLY;',
        'FREQ=WEEKLY;;COUNT=1',
        'INTERVAL=2',
      ];

      for (final rrule in invalid) {
        final decision = policy.validateRrule(rrule);
        expect(decision.allowed, isFalse, reason: rrule);
        expect(decision.code, 'INVALID_RRULE', reason: rrule);
      }
    });

    test('isRecurring e isExceptionOccurrence', () {
      expect(build().isRecurring(), isFalse);
      expect(build(rrule: '').isRecurring(), isFalse);
      expect(build(rrule: '  ').isRecurring(), isFalse);
      expect(build(rrule: 'FREQ=DAILY').isRecurring(), isTrue);

      expect(build().isExceptionOccurrence(), isFalse);
      expect(
        build(isRecurrenceException: true).isExceptionOccurrence(),
        isTrue,
      );
    });

    test('isActiveForOverlap solo scheduled/confirmed no eliminadas', () {
      for (final status in [
        AppointmentStatus.scheduled,
        AppointmentStatus.confirmed,
      ]) {
        expect(
          build(status: status).isActiveForOverlap(),
          isTrue,
          reason: status,
        );
      }

      for (final status in [
        AppointmentStatus.completed,
        AppointmentStatus.cancelled,
        AppointmentStatus.noShow,
      ]) {
        expect(
          build(status: status).isActiveForOverlap(),
          isFalse,
          reason: status,
        );
      }

      expect(build(isDeleted: true).isActiveForOverlap(), isFalse);
    });

    test('hasOverlap usa intersección semiabierta [start, end)', () {
      final policy = build();
      final existing = [(1000, 2000), (3000, 4000)];

      bool overlap(int start, int end) => policy.hasOverlap(
        candidateStart: start,
        candidateEnd: end,
        existingRanges: existing,
      );

      // Termina justo donde empieza el existente: no solapan.
      expect(overlap(500, 1000), isFalse);
      // Empieza justo donde termina el existente: no solapan.
      expect(overlap(2000, 3000), isFalse);
      // Solape parcial por la izquierda/derecha.
      expect(overlap(1900, 2100), isTrue);
      expect(overlap(3500, 3600), isTrue);
      // Contención total en ambos sentidos.
      expect(overlap(1200, 1800), isTrue);
      expect(overlap(500, 4500), isTrue);
      // Coincidencia exacta.
      expect(overlap(3000, 4000), isTrue);
      // Sin rangos existentes.
      expect(
        policy.hasOverlap(
          candidateStart: 0,
          candidateEnd: 10,
          existingRanges: const [],
        ),
        isFalse,
      );
    });

    test('transiciones permitidas desde scheduled y confirmed', () {
      expect(
        build(status: 'scheduled').canTransitionStatus('confirmed').allowed,
        isTrue,
      );
      expect(
        build(status: 'scheduled').canTransitionStatus('cancelled').allowed,
        isTrue,
      );
      expect(
        build(status: 'scheduled').canTransitionStatus('no_show').allowed,
        isTrue,
      );
      expect(
        build(status: 'confirmed').canTransitionStatus('completed').allowed,
        isTrue,
      );
      expect(
        build(status: 'confirmed').canTransitionStatus('cancelled').allowed,
        isTrue,
      );
      expect(
        build(status: 'confirmed').canTransitionStatus('no_show').allowed,
        isTrue,
      );
    });

    test('transiciones inválidas producen INVALID_STATUS_TRANSITION', () {
      final invalid = <(String, String)>[
        ('scheduled', 'completed'),
        ('scheduled', 'scheduled'),
        ('scheduled', 'weird'),
        ('confirmed', 'scheduled'),
        ('confirmed', 'confirmed'),
        ('confirmed', 'weird'),
      ];

      for (final (from, to) in invalid) {
        final decision = build(status: from).canTransitionStatus(to);
        expect(decision.allowed, isFalse, reason: '$from -> $to');
        expect(
          decision.code,
          'INVALID_STATUS_TRANSITION',
          reason: '$from -> $to',
        );
      }
    });

    test('estados terminales no admiten transiciones', () {
      for (final terminal in [
        AppointmentStatus.completed,
        AppointmentStatus.cancelled,
        AppointmentStatus.noShow,
      ]) {
        for (final next in [
          AppointmentStatus.scheduled,
          AppointmentStatus.confirmed,
          AppointmentStatus.completed,
          AppointmentStatus.cancelled,
          AppointmentStatus.noShow,
        ]) {
          final decision = build(status: terminal).canTransitionStatus(next);
          expect(decision.allowed, isFalse, reason: '$terminal -> $next');
          expect(
            decision.code,
            'TERMINAL_STATUS',
            reason: '$terminal -> $next',
          );
        }
      }
    });

    test('estado actual desconocido produce INVALID_STATUS_TRANSITION', () {
      final decision = build(status: 'weird').canTransitionStatus('confirmed');
      expect(decision.allowed, isFalse);
      expect(decision.code, 'INVALID_STATUS_TRANSITION');
    });
  });

  group('AppointmentRequestPolicy', () {
    test('pending puede aprobarse y rechazarse', () {
      const policy = AppointmentRequestPolicy(
        status: AppointmentRequestStatus.pending,
      );

      expect(policy.canApprove().allowed, isTrue);
      expect(policy.canReject().allowed, isTrue);
    });

    test('cualquier estado distinto de pending se rechaza', () {
      for (final status in [
        AppointmentRequestStatus.approved,
        AppointmentRequestStatus.rejected,
        AppointmentRequestStatus.cancelled,
        'weird',
      ]) {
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
