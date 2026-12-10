import '../common/policy_decision.dart';

/// Reglas puras de los movimientos de caja (entradas y salidas).
///
/// Espeja `core/policies/cash_movements/cash_movement_policy.py`.
final class CashMovementPolicy {
  const CashMovementPolicy._();

  static PolicyDecision validateCreation({
    required bool billingEnabled,
    required int amount,
    required String reason,
  }) {
    if (!billingEnabled) {
      return const PolicyDecision.deny(
        code: 'BILLING_MODULE_DISABLED',
        reason: 'El módulo de facturación está deshabilitado.',
      );
    }

    if (amount <= 0) {
      return const PolicyDecision.deny(
        code: 'CASH_MOVEMENT_INVALID_AMOUNT',
        reason: 'El monto del movimiento de caja debe ser mayor a cero.',
      );
    }

    if (reason.trim().isEmpty) {
      return const PolicyDecision.deny(
        code: 'CASH_MOVEMENT_EMPTY_REASON',
        reason: 'La razón del movimiento de caja es obligatoria.',
      );
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision canModifyOrDelete({
    String? authUserId,
    String? authUserRole,
    required String createdById,
  }) {
    if (authUserId == null || authUserId.trim().isEmpty) {
      return const PolicyDecision.deny(
        code: 'CASH_MOVEMENT_AUTH_REQUIRED',
        reason: 'Se requiere un usuario autenticado para operar sobre el movimiento de caja.',
      );
    }

    if (authUserId == createdById || authUserRole == 'admin') {
      return const PolicyDecision.allow();
    }

    return const PolicyDecision.deny(
      code: 'CASH_MOVEMENT_FORBIDDEN',
      reason: 'Solo el creador del movimiento o un administrador puede modificarlo o anularlo.',
    );
  }
}
