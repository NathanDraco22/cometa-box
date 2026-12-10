import '../common/policy_decision.dart';

/// Decisiones puras sobre una solicitud de cita entrante.
///
/// Espeja `core/policies/appointment_requests/appointment_request_policy.py`:
/// solo las solicitudes `pending` pueden aprobarse o rechazarse.
final class AppointmentRequestPolicy {
  const AppointmentRequestPolicy({required this.status});

  final String status;

  PolicyDecision canApprove() {
    if (status != 'pending') {
      return PolicyDecision.deny(
        code: 'REQUEST_NOT_PENDING',
        reason:
            'Solo las solicitudes pendientes pueden aprobarse '
            '(estado actual: $status).',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision canReject() {
    if (status != 'pending') {
      return PolicyDecision.deny(
        code: 'REQUEST_NOT_PENDING',
        reason:
            'Solo las solicitudes pendientes pueden rechazarse '
            '(estado actual: $status).',
      );
    }
    return const PolicyDecision.allow();
  }
}
