import '../common/policy_decision.dart';

/// Decisiones puras de autorización sobre un usuario.
///
/// Espeja `core/policies/users/user_policy.py`. La bandera
/// `canReceiveAppointments` se guarda internamente como
/// [receivesAppointments] para no colisionar con el método
/// [canReceiveAppointments].
final class UserPolicy {
  UserPolicy({
    required this.userId,
    required this.role,
    required this.accessLevel,
    bool canReceiveAppointments = false,
    this.isActive = true,
    this.isDeleted = false,
  }) : receivesAppointments = canReceiveAppointments;

  final String userId;
  final String role;
  final int accessLevel;
  final bool receivesAppointments;
  final bool isActive;
  final bool isDeleted;

  /// El usuario puede operar: está activo y no fue eliminado.
  bool get isUsable => isActive && !isDeleted;

  /// Admin o nivel de acceso alto puede gestionar cualquier cita.
  bool canManageAllAppointments() {
    if (!isUsable) return false;
    return role == 'admin' || accessLevel >= 100;
  }

  /// El usuario está habilitado y vigente para recibir citas.
  bool canReceiveAppointments() {
    return isUsable && receivesAppointments;
  }

  /// Puede modificar la cita asignada a [assignedUserId].
  PolicyDecision canModifyAppointment(String assignedUserId) {
    if (isDeleted) {
      return const PolicyDecision.deny(
        code: 'USER_DELETED',
        reason: 'El usuario fue eliminado.',
      );
    }
    if (!isActive) {
      return const PolicyDecision.deny(
        code: 'USER_INACTIVE',
        reason: 'El usuario está inactivo.',
      );
    }
    if (canManageAllAppointments()) {
      return const PolicyDecision.allow();
    }
    if (assignedUserId == userId) {
      return const PolicyDecision.allow();
    }
    return const PolicyDecision.deny(
      code: 'APPOINTMENT_NOT_ASSIGNED',
      reason: 'La cita no está asignada a este usuario.',
    );
  }
}
