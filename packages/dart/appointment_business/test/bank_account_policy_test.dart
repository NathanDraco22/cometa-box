import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('BankAccountPolicy', () {
    test('requiresBankAccount solo para card/transfer con flag activo', () {
      expect(BankAccountPolicy.requiresBankAccount(true, 'card'), isTrue);
      expect(BankAccountPolicy.requiresBankAccount(true, 'transfer'), isTrue);
      expect(
        BankAccountPolicy.requiresBankAccount(true, ' TRANSFER '),
        isTrue,
      );
      expect(BankAccountPolicy.requiresBankAccount(true, 'cash'), isFalse);
      expect(BankAccountPolicy.requiresBankAccount(true, 'credit'), isFalse);
      expect(BankAccountPolicy.requiresBankAccount(false, 'card'), isFalse);
    });

    test('shouldClearBankAccount para métodos sin banco', () {
      expect(BankAccountPolicy.shouldClearBankAccount('cash'), isTrue);
      expect(BankAccountPolicy.shouldClearBankAccount('credit'), isTrue);
      expect(BankAccountPolicy.shouldClearBankAccount('other'), isTrue);
      expect(BankAccountPolicy.shouldClearBankAccount('card'), isFalse);
      expect(BankAccountPolicy.shouldClearBankAccount('transfer'), isFalse);
    });

    test('validatePaymentBankAccount exige cuenta cuando corresponde', () {
      final missing = BankAccountPolicy.validatePaymentBankAccount(
        useBankAccounts: true,
        paymentType: 'transfer',
        bankAccountId: '   ',
      );
      expect(missing.allowed, isFalse);
      expect(missing.code, 'BANK_ACCOUNT_REQUIRED');

      final present = BankAccountPolicy.validatePaymentBankAccount(
        useBankAccounts: true,
        paymentType: 'card',
        bankAccountId: 'ba_01',
      );
      expect(present.allowed, isTrue);
      expect(present.code, isNull);

      final cash = BankAccountPolicy.validatePaymentBankAccount(
        useBankAccounts: true,
        paymentType: 'cash',
        bankAccountId: null,
      );
      expect(cash.allowed, isTrue);

      final disabled = BankAccountPolicy.validatePaymentBankAccount(
        useBankAccounts: false,
        paymentType: 'card',
        bankAccountId: null,
      );
      expect(disabled.allowed, isTrue);
    });

    test('validateMixedPaymentBankAccounts valida cada tramo', () {
      final allowed = BankAccountPolicy.validateMixedPaymentBankAccounts(
        useBankAccounts: true,
        parts: const [
          BankAccountPaymentPart(paymentType: 'cash'),
          BankAccountPaymentPart(
            paymentType: 'card',
            bankAccountId: 'ba_01',
          ),
          BankAccountPaymentPart(
            paymentType: 'transfer',
            bankAccountId: 'ba_02',
          ),
        ],
      );
      expect(allowed.allowed, isTrue);

      final denied = BankAccountPolicy.validateMixedPaymentBankAccounts(
        useBankAccounts: true,
        parts: const [
          BankAccountPaymentPart(paymentType: 'cash'),
          BankAccountPaymentPart(paymentType: 'transfer'),
        ],
      );
      expect(denied.allowed, isFalse);
      expect(denied.code, 'BANK_ACCOUNT_REQUIRED');

      final disabled = BankAccountPolicy.validateMixedPaymentBankAccounts(
        useBankAccounts: false,
        parts: const [BankAccountPaymentPart(paymentType: 'card')],
      );
      expect(disabled.allowed, isTrue);
    });

    test('validateBankAccountFields exige los cuatro campos', () {
      final allowed = BankAccountPolicy.validateBankAccountFields(
        bankCode: 'HN_BAC',
        bankName: 'BAC',
        accountName: 'Ventas',
        holderName: 'Titular',
      );
      expect(allowed.allowed, isTrue);

      final invalid = BankAccountPolicy.validateBankAccountFields(
        bankCode: 'HN_BAC',
        bankName: '   ',
        accountName: 'Ventas',
        holderName: 'Titular',
      );
      expect(invalid.allowed, isFalse);
      expect(invalid.code, 'BANK_ACCOUNT_INVALID');

      final missingCode = BankAccountPolicy.validateBankAccountFields(
        bankCode: null,
        bankName: 'BAC',
        accountName: 'Ventas',
        holderName: 'Titular',
      );
      expect(missingCode.allowed, isFalse);
      expect(missingCode.code, 'BANK_ACCOUNT_INVALID');
    });

    test('defaultErrorMessages cubre los códigos del módulo', () {
      for (final code in [
        'BANK_ACCOUNT_REQUIRED',
        'BANK_ACCOUNT_NOT_FOUND',
        'BANK_ACCOUNT_INACTIVE',
        'BANK_ACCOUNT_INVALID',
      ]) {
        expect(
          defaultErrorMessages[code],
          isNotNull,
          reason: 'Falta el mensaje para $code',
        );
      }
    });
  });
}
