import '../common/policy_decision.dart';

/// Reglas puras para sucursales (`Branch`) y validación de `branchId`.
///
/// Espeja `core/policies/branches/branch_policy.py`.
final class BranchPolicy {
  const BranchPolicy._();

  static const String originBranchId = 'ORIGIN_BRANCH';

  static bool isOriginBranch(String branchId) => branchId == originBranchId;

  static PolicyDecision canDelete(String branchId) {
    if (isOriginBranch(branchId)) {
      return const PolicyDecision.deny(
        code: 'ORIGIN_BRANCH_CANNOT_DELETE',
        reason: 'No se puede eliminar la sucursal principal por defecto.',
      );
    }
    return const PolicyDecision.allow();
  }

  static PolicyDecision canDeactivate(String branchId) {
    if (isOriginBranch(branchId)) {
      return const PolicyDecision.deny(
        code: 'ORIGIN_BRANCH_CANNOT_DEACTIVATE',
        reason: 'No se puede desactivar la sucursal principal por defecto.',
      );
    }
    return const PolicyDecision.allow();
  }

  static PolicyDecision validateBranchMatch({
    required String documentBranchId,
    required String relatedBranchId,
  }) {
    if (documentBranchId != relatedBranchId) {
      return const PolicyDecision.deny(
        code: 'BRANCH_MISMATCH',
        reason:
            'El documento pertenece a una sucursal distinta a la entidad relacionada.',
      );
    }
    return const PolicyDecision.allow();
  }
}
