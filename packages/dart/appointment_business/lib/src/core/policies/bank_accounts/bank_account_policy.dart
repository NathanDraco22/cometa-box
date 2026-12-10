import '../common/policy_decision.dart';

/// Tramo de pago mínimo requerido para validar cuentas bancarias.
///
/// En Fase 2 los `MixedPaymentPart` se mapean a este objeto antes de llamar a
/// la policy, manteniéndola pura y sin dependencias de modelos transaccionales.
final class BankAccountPaymentPart {
  const BankAccountPaymentPart({
    required this.paymentType,
    this.bankAccountId,
  });

  final String paymentType;
  final String? bankAccountId;
}

/// Reglas puras de cuentas bancarias y métodos de pago.
///
/// Espeja `core/policies/bank_accounts/bank_account_policy.py`.
final class BankAccountPolicy {
  const BankAccountPolicy._();

  static const Set<String> paymentTypesRequiringBankAccount = {
    'card',
    'transfer',
  };

  static String _normalized(String? value) =>
      value?.trim().toLowerCase() ?? '';

  /// Solo tarjeta y transferencia exigen cuenta cuando el flag está activo.
  static bool requiresBankAccount(bool useBankAccounts, String paymentType) {
    return useBankAccounts &&
        paymentTypesRequiringBankAccount.contains(_normalized(paymentType));
  }

  /// Métodos que no usan banco deben descartar `bankAccountId`.
  static bool shouldClearBankAccount(String paymentType) {
    return !paymentTypesRequiringBankAccount.contains(
      _normalized(paymentType),
    );
  }

  static PolicyDecision validatePaymentBankAccount({
    required bool useBankAccounts,
    required String paymentType,
    String? bankAccountId,
  }) {
    if (!requiresBankAccount(useBankAccounts, paymentType)) {
      return const PolicyDecision.allow();
    }

    if (_normalized(bankAccountId).isEmpty) {
      return const PolicyDecision.deny(
        code: 'BANK_ACCOUNT_REQUIRED',
        reason:
            'Debe seleccionar una cuenta bancaria para pagos por '
            'transferencia o tarjeta.',
      );
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision validateMixedPaymentBankAccounts({
    required bool useBankAccounts,
    required Iterable<BankAccountPaymentPart> parts,
  }) {
    for (final part in parts) {
      final decision = validatePaymentBankAccount(
        useBankAccounts: useBankAccounts,
        paymentType: part.paymentType,
        bankAccountId: part.bankAccountId,
      );
      if (decision.isDenied) return decision;
    }

    return const PolicyDecision.allow();
  }

  static PolicyDecision validateBankAccountFields({
    required String? bankCode,
    required String? bankName,
    required String? accountName,
    required String? holderName,
  }) {
    final requiredFields = <String, String?>{
      'bankCode': bankCode,
      'bankName': bankName,
      'accountName': accountName,
      'holderName': holderName,
    };

    for (final entry in requiredFields.entries) {
      if ((entry.value ?? '').trim().isEmpty) {
        return PolicyDecision.deny(
          code: 'BANK_ACCOUNT_INVALID',
          reason: 'El campo ${entry.key} es obligatorio.',
        );
      }
    }

    return const PolicyDecision.allow();
  }
}
