import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

const _settings = AppSettingModel(
  enableBillingModule: true,
  currency: AppCurrency.nio,
  secondaryCurrency: AppCurrency.usd,
  exchangeRate: 36,
  allowSecondaryCurrencyPayment: true,
  useMixedPayments: true,
);

AppliedInvoice _applied(int amount, {String invoiceId = 'inv-1'}) {
  return AppliedInvoice(
    invoiceId: invoiceId,
    docNumber: 'FAC-000001',
    amountApplied: amount,
  );
}

void main() {
  group('ReceiptPaymentPolicy', () {
    test('deniega cuando el módulo de facturación está apagado', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings.copyWith(enableBillingModule: false),
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'BILLING_MODULE_DISABLED');
    });

    test('exige total mayor a cero', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 0,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('exige exactamente una factura aplicada', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: const [],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('rechaza más de una factura aplicada', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [
          _applied(500),
          _applied(500, invoiceId: 'inv-2'),
        ],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('exige que la suma aplicada coincida con el total', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(900)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('rechaza montos aplicados no positivos', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(0)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('exige referencia bancaria para tarjeta y transferencia', () {
      for (final method in [PaymentMethod.card, PaymentMethod.transfer]) {
        final decision = ReceiptPaymentPolicy.validate(
          total: 1000,
          appliedInvoices: [_applied(1000)],
          paymentMethod: method,
          bankReference: '   ',
          settings: _settings,
        );

        expect(decision.code, 'RECEIPT_PAYMENT_INVALID', reason: method);
      }

      final allowed = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.card,
        bankReference: 'REF-1',
        settings: _settings,
      );
      expect(allowed.allowed, isTrue);
    });

    test('el detalle de pago solo aplica a efectivo', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.card,
        bankReference: 'REF-1',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1000,
        ),
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('acepta efectivo en moneda principal con vuelto correcto', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1500,
          exchangeRate: 1,
          changeAmount: 500,
        ),
        settings: _settings,
      );

      expect(decision.allowed, isTrue);
    });

    test('rechaza monedas no habilitadas', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'EUR',
          tenderedAmount: 1000,
          exchangeRate: 1,
          changeAmount: 0,
        ),
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('rechaza moneda secundaria deshabilitada o sin tasa', () {
      final disabled = ReceiptPaymentPolicy.validate(
        total: 3600,
        appliedInvoices: [_applied(3600)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'USD',
          tenderedAmount: 100,
          exchangeRate: 36.5,
          changeAmount: 50,
        ),
        settings: _settings.copyWith(allowSecondaryCurrencyPayment: false),
      );
      expect(disabled.code, 'RECEIPT_PAYMENT_INVALID');

      final missingRate = ReceiptPaymentPolicy.validate(
        total: 3600,
        appliedInvoices: [_applied(3600)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'USD',
          tenderedAmount: 100,
          exchangeRate: 36.5,
          changeAmount: 50,
        ),
        settings: _settings.copyWith(exchangeRate: 0),
      );
      expect(missingRate.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('convierte moneda secundaria con half-up y valida el vuelto', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 3600,
        appliedInvoices: [_applied(3600)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'USD',
          tenderedAmount: 100,
          exchangeRate: 36.5,
          changeAmount: 50,
        ),
        settings: _settings,
      );

      // (100 * 36.5 + 0.5).floor() = 3650; 3650 - 3600 = 50.
      expect(decision.allowed, isTrue);
    });

    test('rechaza vuelto incorrecto o monto insuficiente', () {
      final wrongChange = ReceiptPaymentPolicy.validate(
        total: 3600,
        appliedInvoices: [_applied(3600)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'USD',
          tenderedAmount: 100,
          exchangeRate: 36.5,
          changeAmount: 0,
        ),
        settings: _settings,
      );
      expect(wrongChange.code, 'RECEIPT_PAYMENT_INVALID');

      final insufficient = ReceiptPaymentPolicy.validate(
        total: 4000,
        appliedInvoices: [_applied(4000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'USD',
          tenderedAmount: 100,
          exchangeRate: 36.5,
          changeAmount: 0,
        ),
        settings: _settings,
      );
      expect(insufficient.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('rechaza montos negativos', () {
      final decision = ReceiptPaymentPolicy.validate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: -1,
          exchangeRate: 1,
          changeAmount: 0,
        ),
        settings: _settings,
      );

      expect(decision.code, 'RECEIPT_PAYMENT_INVALID');
    });

    test('evaluate es un alias de validate', () {
      final decision = ReceiptPaymentPolicy.evaluate(
        total: 1000,
        appliedInvoices: [_applied(1000)],
        paymentMethod: PaymentMethod.cash,
        bankReference: '',
        settings: _settings,
      );

      expect(decision.allowed, isTrue);
    });
  });
}
