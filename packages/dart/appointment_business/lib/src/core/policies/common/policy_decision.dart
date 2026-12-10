/// Resultado puro de una validación de negocio.
///
/// `allowed` indica si la acción está permitida. Cuando se deniega, `code`
/// identifica el motivo de forma estable y `reason` lo describe para humanos.
final class PolicyDecision {
  const PolicyDecision._({required this.allowed, this.code, this.reason});

  const PolicyDecision.allow() : this._(allowed: true);

  const PolicyDecision.deny({required String code, required String reason})
    : this._(allowed: false, code: code, reason: reason);

  final bool allowed;
  final String? code;
  final String? reason;

  bool get isDenied => !allowed;

  @override
  String toString() {
    if (allowed) return 'PolicyDecision.allowed';
    return 'PolicyDecision.denied(code: $code, reason: $reason)';
  }
}
