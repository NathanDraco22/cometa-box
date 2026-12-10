import '../common/policy_decision.dart';

/// Decisiones puras sobre una cita: tiempos, recurrencia, solape y estado.
///
/// Espeja `core/policies/appointments/appointment_policy.py`. La validación de
/// RRULE es sintáctica básica (no expande ocurrencias).
final class AppointmentPolicy {
  const AppointmentPolicy({
    required this.status,
    required this.startAt,
    required this.endAt,
    this.rrule,
    this.isDeleted = false,
    this.isRecurrenceException = false,
  });

  final String status;
  final int startAt;
  final int endAt;
  final String? rrule;
  final bool isDeleted;
  final bool isRecurrenceException;

  static const Set<String> activeOverlapStatuses = {'scheduled', 'confirmed'};

  static const Map<String, Set<String>> allowedTransitions = {
    'scheduled': {'confirmed', 'cancelled', 'no_show'},
    'confirmed': {'completed', 'cancelled', 'no_show'},
    'completed': <String>{},
    'cancelled': <String>{},
    'no_show': <String>{},
  };

  static const Set<String> terminalStatuses = {
    'completed',
    'cancelled',
    'no_show',
  };

  static const Set<String> _validFrequencies = {
    'SECONDLY',
    'MINUTELY',
    'HOURLY',
    'DAILY',
    'WEEKLY',
    'MONTHLY',
    'YEARLY',
  };

  PolicyDecision validateTimeRange(int startAt, int endAt) {
    if (endAt <= startAt) {
      return const PolicyDecision.deny(
        code: 'INVALID_TIME_RANGE',
        reason: 'La hora de fin debe ser posterior a la hora de inicio.',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision validateRrule(String? rrule) {
    if (rrule == null) {
      return const PolicyDecision.allow();
    }
    if (!isValidRrule(rrule)) {
      return const PolicyDecision.deny(
        code: 'INVALID_RRULE',
        reason: 'La regla de recurrencia RRULE no es válida.',
      );
    }
    return const PolicyDecision.allow();
  }

  /// Validación sintáctica básica: `RRULE:` opcional, pares `CLAVE=VALOR`
  /// separados por `;` y una frecuencia iCalendar conocida.
  static bool isValidRrule(String rrule) {
    var value = rrule.trim();
    if (value.isEmpty) return false;

    if (value.toUpperCase().startsWith('RRULE:')) {
      value = value.substring('RRULE:'.length);
    }
    if (value.trim().isEmpty) return false;

    final parts = value.split(';');
    String? frequency;
    for (final part in parts) {
      if (part.trim().isEmpty) return false;
      final separator = part.indexOf('=');
      if (separator <= 0 || separator == part.length - 1) return false;

      final key = part.substring(0, separator).trim().toUpperCase();
      final partValue = part.substring(separator + 1).trim();
      if (key.isEmpty || partValue.isEmpty) return false;
      if (key == 'FREQ') {
        frequency = partValue.toUpperCase();
      }
    }

    return frequency != null && _validFrequencies.contains(frequency);
  }

  bool isRecurring() => rrule != null && rrule!.trim().isNotEmpty;

  /// Una ocurrencia excepcional pertenece a una serie pero no la repite.
  bool isExceptionOccurrence() => isRecurrenceException;

  bool isActiveForOverlap() {
    return !isDeleted && activeOverlapStatuses.contains(status);
  }

  /// Intersección semiabierta `[start, end)` con algún rango existente.
  bool hasOverlap({
    required int candidateStart,
    required int candidateEnd,
    required List<(int, int)> existingRanges,
  }) {
    for (final (existingStart, existingEnd) in existingRanges) {
      if (candidateStart < existingEnd && candidateEnd > existingStart) {
        return true;
      }
    }
    return false;
  }

  PolicyDecision canTransitionStatus(String nextStatus) {
    final allowed = allowedTransitions[status];
    if (allowed == null) {
      return PolicyDecision.deny(
        code: 'INVALID_STATUS_TRANSITION',
        reason: 'Estado actual desconocido: $status.',
      );
    }
    if (terminalStatuses.contains(status)) {
      return PolicyDecision.deny(
        code: 'TERMINAL_STATUS',
        reason: "El estado '$status' no admite transiciones.",
      );
    }
    if (!allowed.contains(nextStatus)) {
      return PolicyDecision.deny(
        code: 'INVALID_STATUS_TRANSITION',
        reason: "No se puede pasar de '$status' a '$nextStatus'.",
      );
    }
    return const PolicyDecision.allow();
  }
}
