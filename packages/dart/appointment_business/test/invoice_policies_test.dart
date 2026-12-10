import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('InvoicePolicy', () {
    test('canEdit solo permite borradores', () {
      expect(const InvoicePolicy(status: 'draft').canEdit().allowed, isTrue);

      final decision = const InvoicePolicy(status: 'completed').canEdit();
      expect(decision.isDenied, isTrue);
      expect(decision.code, 'INVOICE_NOT_DRAFT');
    });

    test('canComplete exige borrador y al menos un ítem', () {
      expect(
        const InvoicePolicy(
          status: 'draft',
          saleItemsCount: 1,
        ).canComplete().allowed,
        isTrue,
      );
      expect(
        const InvoicePolicy(status: 'draft').canComplete().code,
        'INVOICE_EMPTY_ITEMS',
      );
      expect(
        const InvoicePolicy(
          status: 'completed',
          saleItemsCount: 1,
        ).canComplete().code,
        'INVOICE_NOT_DRAFT',
      );
    });

    test('canCancel permite draft/completed y rechaza canceladas', () {
      expect(const InvoicePolicy(status: 'draft').canCancel().allowed, isTrue);
      expect(
        const InvoicePolicy(status: 'completed').canCancel().allowed,
        isTrue,
      );

      final decision = const InvoicePolicy(status: 'cancelled').canCancel();
      expect(decision.isDenied, isTrue);
      expect(decision.code, 'INVOICE_ALREADY_CANCELLED');
    });

    test('canReceivePayment valida estado, saldo y monto', () {
      const policy = InvoicePolicy(
        status: 'completed',
        financialStatus: 'partiallyPaid',
        total: 1000,
        amountPaid: 200,
      );

      expect(policy.totalRemaining, 800);
      expect(policy.canReceivePayment(500).allowed, isTrue);
      expect(policy.canReceivePayment(801).code, 'PAYMENT_EXCEEDS_REMAINING');
      expect(policy.canReceivePayment(0).code, 'PAYMENT_EXCEEDS_REMAINING');
      expect(
        const InvoicePolicy(status: 'draft').canReceivePayment(100).code,
        'INVOICE_NOT_COMPLETED',
      );
      expect(
        const InvoicePolicy(
          status: 'completed',
          financialStatus: 'paid',
          total: 1000,
          amountPaid: 1000,
        ).canReceivePayment(100).code,
        'INVOICE_ALREADY_PAID',
      );
    });

    test('computeFinancialStatus replica las reglas del backend', () {
      expect(InvoicePolicy.computeFinancialStatus(1000, 0), 'pending');
      expect(InvoicePolicy.computeFinancialStatus(0, 0), 'paid');
      expect(InvoicePolicy.computeFinancialStatus(1000, 500), 'partiallyPaid');
      expect(InvoicePolicy.computeFinancialStatus(1000, 1000), 'paid');
      expect(InvoicePolicy.computeFinancialStatus(1000, 1200), 'paid');
    });

    test('shouldAffectStock solo para productType item', () {
      expect(
        InvoicePolicy.shouldAffectStock(
          const SaleItem(product: ProductItem(productType: ProductType.item)),
        ),
        isTrue,
      );
      expect(
        InvoicePolicy.shouldAffectStock(
          const SaleItem(
            product: ProductItem(productType: ProductType.service),
          ),
        ),
        isFalse,
      );
      expect(
        InvoicePolicy.shouldAffectStock(
          const SaleItem(
            product: ProductItem(productType: ProductType.nonInventory),
          ),
        ),
        isFalse,
      );
    });
  });

  group('MixedPaymentPolicy', () {
    test('un pago no combinado no admite tramos', () {
      final decision = MixedPaymentPolicy.evaluate(
        paymentType: PaymentType.cash,
        total: 1000,
        parts: const [MixedPaymentPart(method: 'cash', amount: 1000)],
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'MIXED_PAYMENT_INVALID');
    });

    test('un pago no combinado sin tramos es válido', () {
      final decision = MixedPaymentPolicy.evaluate(
        paymentType: PaymentType.cash,
        total: 1000,
        parts: const [],
      );

      expect(decision.allowed, isTrue);
    });

    test('exige al menos dos métodos distintos y rechaza duplicados', () {
      final decision = MixedPaymentPolicy.evaluate(
        paymentType: PaymentType.mixed,
        total: 1000,
        parts: const [
          MixedPaymentPart(method: 'cash', amount: 600),
          MixedPaymentPart(method: 'cash', amount: 400),
        ],
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'MIXED_PAYMENT_INVALID');

      expect(
        MixedPaymentPolicy.evaluate(
          paymentType: PaymentType.mixed,
          total: 1000,
          parts: const [
            MixedPaymentPart(method: 'cash', amount: 300),
            MixedPaymentPart(method: 'cash', amount: 300),
            MixedPaymentPart(method: 'card', amount: 400),
          ],
        ).code,
        'MIXED_PAYMENT_INVALID',
      );
    });

    test('rechaza métodos no permitidos y montos no positivos', () {
      expect(
        MixedPaymentPolicy.evaluate(
          paymentType: PaymentType.mixed,
          total: 1000,
          parts: const [
            MixedPaymentPart(method: 'check', amount: 600),
            MixedPaymentPart(method: 'cash', amount: 400),
          ],
        ).code,
        'MIXED_PAYMENT_INVALID',
      );

      expect(
        MixedPaymentPolicy.evaluate(
          paymentType: PaymentType.mixed,
          total: 1000,
          parts: const [
            MixedPaymentPart(method: 'cash', amount: 0),
            MixedPaymentPart(method: 'card', amount: 1000),
          ],
        ).code,
        'MIXED_PAYMENT_INVALID',
      );
    });

    test('rechaza suma insuficiente', () {
      final decision = MixedPaymentPolicy.evaluate(
        paymentType: PaymentType.mixed,
        total: 1000,
        parts: const [
          MixedPaymentPart(method: 'cash', amount: 400),
          MixedPaymentPart(method: 'card', amount: 400),
        ],
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'MIXED_PAYMENT_INVALID');
    });

    test('el excedente requiere efectivo que lo cubra', () {
      expect(
        MixedPaymentPolicy.evaluate(
          paymentType: PaymentType.mixed,
          total: 1000,
          parts: const [
            MixedPaymentPart(method: 'cash', amount: 100),
            MixedPaymentPart(method: 'card', amount: 1000),
          ],
        ).code,
        'MIXED_PAYMENT_INVALID',
      );

      expect(
        MixedPaymentPolicy.evaluate(
          paymentType: PaymentType.mixed,
          total: 1000,
          parts: const [
            MixedPaymentPart(method: 'card', amount: 600),
            MixedPaymentPart(method: 'transfer', amount: 500),
          ],
        ).code,
        'MIXED_PAYMENT_INVALID',
      );
    });

    test('calcula vuelto y montos aplicados', () {
      final decision = MixedPaymentPolicy.evaluate(
        paymentType: PaymentType.mixed,
        total: 1000,
        parts: const [
          MixedPaymentPart(method: 'cash', amount: 500),
          MixedPaymentPart(method: 'card', amount: 700),
        ],
      );

      expect(decision.allowed, isTrue);
      expect(decision.changeAmount, 200);
      expect(decision.appliedAmounts, [300, 700]);
    });
  });

  group('InvoiceTotalsPolicy', () {
    test('normaliza descuento porcentual e IVA por producto', () {
      final items = InvoiceTotalsPolicy.normalizeSaleItems(const [
        SaleItem(
          product: ProductItem(hasIva: true),
          quantity: 2,
          price: 500,
          discountType: DiscountType.percentage,
          discountValue: 10,
        ),
      ], 15);

      final item = items.single;
      expect(item.subTotal, 1000);
      expect(item.totalDiscount, 100);
      expect(item.iva, 135);
      expect(item.total, 1035);
    });

    test('normaliza descuento por monto y no aplica IVA sin hasIva', () {
      final items = InvoiceTotalsPolicy.normalizeSaleItems(const [
        SaleItem(
          product: ProductItem(hasIva: false),
          quantity: 1,
          price: 1000,
          discountType: DiscountType.amount,
          discountValue: 250,
        ),
      ], 15);

      final item = items.single;
      expect(item.totalDiscount, 250);
      expect(item.iva, 0);
      expect(item.total, 750);
    });

    test('redondea half-up descuentos e IVA', () {
      final items = InvoiceTotalsPolicy.normalizeSaleItems(const [
        SaleItem(
          product: ProductItem(hasIva: true),
          quantity: 1,
          price: 333,
          discountType: DiscountType.percentage,
          discountValue: 15,
        ),
      ], 15);

      final item = items.single;
      expect(item.totalDiscount, 50);
      expect(item.subTotal, 333);
      expect(item.iva, 42);
      expect(item.total, 325);
    });

    test('calcula totales globales y limita el total a cero', () {
      final items = InvoiceTotalsPolicy.normalizeSaleItems(const [
        SaleItem(
          product: ProductItem(hasIva: true),
          quantity: 1,
          cost: 300,
          price: 1000,
          discountType: DiscountType.percentage,
          discountValue: 10,
        ),
        SaleItem(
          product: ProductItem(hasIva: false),
          quantity: 2,
          cost: 100,
          price: 500,
        ),
      ], 15);

      final breakdown = InvoiceTotalsPolicy.calculateInvoiceTotals(
        items,
        DiscountType.percentage,
        10,
      );

      expect(breakdown.items, items);
      expect(breakdown.subTotal, 2000);
      expect(breakdown.itemDiscounts, 100);
      expect(breakdown.totalIva, 135);
      expect(breakdown.totalCost, 500);
      expect(breakdown.invoiceDiscount, 204);
      expect(breakdown.total, 1831);

      final capped = InvoiceTotalsPolicy.calculateInvoiceTotals(
        items,
        DiscountType.amount,
        999999,
      );
      expect(capped.invoiceDiscount, 2035);
      expect(capped.total, 0);
    });
  });

  group('InvoicePaymentPolicy', () {
    const enabled = AppSettingModel(
      enableBillingModule: true,
      currency: AppCurrency.nio,
      secondaryCurrency: AppCurrency.usd,
      allowSecondaryCurrencyPayment: true,
      exchangeRate: 36.5,
      useMixedPayments: true,
    );

    test('deniega si la facturación está desactivada', () {
      final decision = InvoicePaymentPolicy.validate(
        paymentType: PaymentType.cash,
        bankReference: '',
        settings: enabled.copyWith(enableBillingModule: false),
        total: 1000,
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'BILLING_MODULE_DISABLED');
    });

    test('exige referencia bancaria en tarjeta y transferencia', () {
      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.card,
          bankReference: '   ',
          settings: enabled,
          total: 1000,
        ).code,
        'INVOICE_PAYMENT_INVALID',
      );
      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.transfer,
          bankReference: 'REF-1',
          settings: enabled,
          total: 1000,
        ).allowed,
        isTrue,
      );
    });

    test('deniega moneda no habilitada o secundaria desactivada', () {
      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.cash,
          bankReference: '',
          paymentDetail: const PaymentDetail(
            paidCurrency: 'EUR',
            tenderedAmount: 1000,
            changeAmount: 0,
          ),
          settings: enabled,
          total: 1000,
        ).code,
        'INVOICE_PAYMENT_INVALID',
      );

      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.cash,
          bankReference: '',
          paymentDetail: const PaymentDetail(
            paidCurrency: 'USD',
            tenderedAmount: 100,
            exchangeRate: 36.5,
            changeAmount: 650,
          ),
          settings: enabled.copyWith(allowSecondaryCurrencyPayment: false),
          total: 3000,
        ).code,
        'INVOICE_PAYMENT_INVALID',
      );
    });

    test('convierte moneda secundaria y valida el vuelto', () {
      const detail = PaymentDetail(
        paidCurrency: 'USD',
        tenderedAmount: 100,
        exchangeRate: 36.5,
        changeAmount: 650,
      );

      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.cash,
          bankReference: '',
          paymentDetail: detail,
          settings: enabled,
          total: 3000,
        ).allowed,
        isTrue,
      );

      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.cash,
          bankReference: '',
          paymentDetail: const PaymentDetail(
            paidCurrency: 'USD',
            tenderedAmount: 100,
            exchangeRate: 36.5,
            changeAmount: 0,
          ),
          settings: enabled,
          total: 3000,
        ).code,
        'INVOICE_PAYMENT_INVALID',
      );
    });

    test('deniega detalle de efectivo en un pago no efectivo', () {
      final decision = InvoicePaymentPolicy.validate(
        paymentType: PaymentType.card,
        bankReference: 'REF-1',
        paymentDetail: const PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1000,
          changeAmount: 0,
        ),
        settings: enabled,
        total: 1000,
      );

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'INVOICE_PAYMENT_INVALID');
    });

    test('respeta el flag useMixedPayments', () {
      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.mixed,
          bankReference: '',
          settings: enabled.copyWith(useMixedPayments: false),
          total: 1000,
        ).code,
        'MIXED_PAYMENT_INVALID',
      );

      expect(
        InvoicePaymentPolicy.validate(
          paymentType: PaymentType.mixed,
          bankReference: '',
          settings: enabled,
          total: 1000,
        ).allowed,
        isTrue,
      );
    });
  });
}
