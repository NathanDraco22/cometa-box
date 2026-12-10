import 'dart:convert';
import 'dart:io';

import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

Map<String, dynamic> _loadOpenApi() {
  final candidates = [
    // cwd = raíz del paquete (packages/dart/appointment_business)
    File('../../../backend/openapi.json'),
    // cwd = test/ (packages/dart/appointment_business/test)
    File('../../../../backend/openapi.json'),
    // Fallbacks por si se ejecuta desde otras ubicaciones.
    File('../../backend/openapi.json'),
    File('backend/openapi.json'),
  ];

  for (final file in candidates) {
    if (file.existsSync()) {
      final decoded = jsonDecode(file.readAsStringSync());
      if (decoded is Map<String, dynamic>) return decoded;
      throw StateError('openapi.json no contiene un objeto JSON.');
    }
  }

  fail(
    'No se encontró backend/openapi.json. Buscado en: '
    '${candidates.map((f) => f.absolute.path).join(', ')}',
  );
}

void main() {
  late Map<String, dynamic> spec;
  late Map<String, dynamic> schemas;
  late Map<String, dynamic> paths;

  setUpAll(() {
    spec = _loadOpenApi();
    schemas = spec['components']['schemas'] as Map<String, dynamic>;
    paths = spec['paths'] as Map<String, dynamic>;
  });

  Map<String, dynamic> schema(String name) {
    final value = schemas[name];
    expect(value, isNotNull, reason: 'Falta el schema $name en openapi.json');
    return value as Map<String, dynamic>;
  }

  Set<String> propertiesOf(String name) {
    final properties = schema(name)['properties'] as Map<String, dynamic>;
    return properties.keys.cast<String>().toSet();
  }

  Set<String> requiredOf(String name) {
    final required = schema(name)['required'] as List<dynamic>?;
    return (required ?? const []).cast<String>().toSet();
  }

  void expectSchemaCovers(String schemaName, Map<String, dynamic> json) {
    final properties = propertiesOf(schemaName);
    for (final key in json.keys) {
      expect(
        properties,
        contains(key),
        reason: '$schemaName no declara la propiedad "$key" que serializa Dart',
      );
    }
  }

  group('Paths', () {
    test('existen los endpoints usados por el paquete', () {
      const required = <String, List<String>>{
        '/api/v1/app-settings': ['get', 'patch'],
        '/api/v1/bank-accounts': ['get', 'post'],
        '/api/v1/bank-accounts/{bank_account_id}': [
          'get',
          'patch',
          'delete',
        ],
        '/api/v1/products': ['get', 'post'],
        '/api/v1/products/search/{text_query}': ['get'],
        '/api/v1/products/by-ids': ['post'],
        '/api/v1/products/{product_id}': ['get', 'patch', 'delete'],
        '/api/v1/products/{product_id}/stock': ['patch'],
        '/api/v1/product-accounts/product/{product_id}': ['get'],
        '/api/v1/invoices': ['get', 'post'],
        '/api/v1/invoices/doc/{doc_number}': ['get'],
        '/api/v1/invoices/client/{client_id}': ['get'],
        '/api/v1/invoices/pending/{client_id}': ['get'],
        '/api/v1/invoices/{invoice_id}': ['get', 'patch'],
        '/api/v1/invoices/{invoice_id}/complete': ['post'],
        '/api/v1/invoices/{invoice_id}/cancel': ['post'],
        '/api/v1/invoices/totals': ['get'],
        '/api/v1/invoices/totals/by-payment-type': ['get'],
        '/api/v1/invoices/product-sales': ['get'],
        '/api/v1/invoices/by-product/{product_id}': ['get'],
        '/api/v1/invoices/by-product/{product_id}/totals': ['get'],
        '/api/v1/receipts': ['get', 'post'],
        '/api/v1/receipts/invoice/{invoice_id}': ['get'],
        '/api/v1/receipts/totals': ['get'],
        '/api/v1/receipts/totals/by-payment-method': ['get'],
        '/api/v1/receipts/doc/{doc_number}': ['get'],
        '/api/v1/receipts/{receipt_id}': ['get'],
        '/api/v1/receipts/{receipt_id}/cancel': ['post'],
        '/api/v1/devolutions': ['get', 'post'],
        '/api/v1/devolutions/invoice/{invoice_id}': ['get'],
        '/api/v1/devolutions/doc/{doc_number}': ['get'],
        '/api/v1/devolutions/{devolution_id}': ['get', 'patch'],
        '/api/v1/devolutions/{devolution_id}/complete': ['post'],
        '/api/v1/devolutions/{devolution_id}/cancel': ['post'],
        '/api/v1/cash-movements': ['get', 'post'],
        '/api/v1/cash-movements/totals': ['get'],
        '/api/v1/cash-movements/doc/{doc_number}': ['get'],
        '/api/v1/cash-movements/{movement_id}': ['get', 'patch', 'delete'],
        '/api/v1/users': ['get', 'post'],
        '/api/v1/clients': ['get', 'post'],
        '/api/v1/appointments': ['get', 'post'],
        '/api/v1/appointment-requests': ['get', 'post'],
        '/api/v1/auths/login': ['post'],
        '/api/v1/auths/refresh-token': ['post'],
        '/api/v1/auths/check-user': ['post'],
        '/api/v1/appointment-requests/{appointment_request_id}/approve': [
          'post',
        ],
        '/api/v1/appointment-requests/{appointment_request_id}/reject': [
          'post',
        ],
      };

      for (final entry in required.entries) {
        expect(
          paths.keys,
          contains(entry.key),
          reason: 'Falta el path ${entry.key}',
        );
        final operations = paths[entry.key] as Map<String, dynamic>;
        expect(
          operations.keys,
          containsAll(entry.value),
          reason: '${entry.key} no expone ${entry.value}',
        );
      }
    });

    test('los endpoints de detalle por id existen', () {
      const required = <String, List<String>>{
        '/api/v1/users/{user_id}': ['get', 'patch', 'delete'],
        '/api/v1/clients/{client_id}': ['get', 'patch', 'delete'],
        '/api/v1/appointments/{appointment_id}': ['get', 'patch', 'delete'],
        '/api/v1/appointment-requests/{appointment_request_id}': [
          'get',
          'patch',
          'delete',
        ],
      };

      for (final entry in required.entries) {
        expect(paths.keys, contains(entry.key), reason: entry.key);
        final operations = paths[entry.key] as Map<String, dynamic>;
        expect(
          operations.keys,
          containsAll(entry.value),
          reason: '${entry.key} no expone ${entry.value}',
        );
      }
    });
  });

  group('ListResponse', () {
    test('todos los ListResponse_* usan count y data', () {
      const names = [
        'ListResponse_UserInDb_',
        'ListResponse_ClientInDb_',
        'ListResponse_AppointmentInDb_',
        'ListResponse_AppointmentRequestInDb_',
        'ListResponse_ProductInDb_',
        'ListResponse_ProductAccountInDb_',
        'ListResponse_InvoiceInDb_',
        'ListResponse_ReceiptInDb_',
        'ListResponse_DevolutionInDb_',
        'ListResponse_CashMovementInDb_',
        'ListResponse_BankAccountInDb_',
      ];

      for (final name in names) {
        expect(
          propertiesOf(name),
          containsAll(['count', 'data']),
          reason: name,
        );
        expect(requiredOf(name), containsAll(['count', 'data']), reason: name);
      }
    });
  });

  group('Schemas de entidades', () {
    test('UserInDb / CreateUser / UpdateUser cubren los campos Dart', () {
      expectSchemaCovers(
        'UserInDb',
        UserInDb.fromJson(sampleUserJson).toJson(),
      );

      expectSchemaCovers(
        'CreateUser',
        const CreateUser(
          username: 'ana',
          fullName: 'Ana',
          password: 'secret',
          email: 'ana@example.com',
          phone: '555',
          role: UserRole.admin,
          accessLevel: 100,
          canReceiveAppointments: true,
          telegramChatId: '123',
          isActive: true,
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateUser',
        const UpdateUser(
          username: 'ana',
          fullName: 'Ana',
          email: 'ana@example.com',
          phone: '555',
          password: 'secret',
          role: UserRole.staff,
          accessLevel: 10,
          canReceiveAppointments: false,
          telegramChatId: '123',
          isActive: false,
        ).toJson(),
      );

      expect(
        requiredOf('UserInDb'),
        containsAll(['id', 'username', 'fullName', 'createdAt']),
      );
      expect(
        requiredOf('CreateUser'),
        containsAll(['username', 'fullName', 'password']),
      );
      expect(requiredOf('UpdateUser'), isEmpty);
    });

    test('ClientInDb / CreateClient / UpdateClient cubren los campos Dart', () {
      expectSchemaCovers(
        'ClientInDb',
        ClientInDb.fromJson(sampleClientJson).toJson(),
      );

      expectSchemaCovers(
        'CreateClient',
        const CreateClient(
          fullName: 'María',
          phone: '555',
          email: 'maria@example.com',
          notes: 'Notas',
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateClient',
        const UpdateClient(
          fullName: 'María',
          phone: '555',
          email: 'maria@example.com',
          notes: 'Notas',
        ).toJson(),
      );

      expect(
        requiredOf('ClientInDb'),
        containsAll(['id', 'fullName', 'phone', 'createdAt']),
      );
      expect(requiredOf('CreateClient'), containsAll(['fullName', 'phone']));
      expect(requiredOf('UpdateClient'), isEmpty);
    });

    test('AppointmentInDb / Create / Update cubren los campos Dart', () {
      expectSchemaCovers(
        'AppointmentInDb',
        AppointmentInDb.fromJson(sampleAppointmentJson).toJson(),
      );

      expectSchemaCovers(
        'CreateAppointment',
        const CreateAppointment(
          reason: 'Consulta',
          clientId: 'client-1',
          clientName: 'María',
          clientPhone: '555',
          assignedUserId: 'user-1',
          assignedUserName: 'Ana',
          createdByUserId: 'user-2',
          startAt: 1000,
          endAt: 2000,
          title: 'Título',
          serviceType: 'general',
          modality: AppointmentModality.remote,
          location: 'Online',
          priority: AppointmentPriority.urgent,
          status: AppointmentStatus.confirmed,
          confirmedAt: 900,
          cancelledReason: 'Motivo',
          notes: 'Nota',
          internalNotes: 'Interna',
          sourceRequestId: 'req-1',
          rrule: 'FREQ=WEEKLY',
          recurrenceSeriesId: 'series-1',
          recurrenceExceptionDates: [1500],
          isRecurrenceException: true,
          originalStartAt: 1000,
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateAppointment',
        const UpdateAppointment(
          title: 'Título',
          reason: 'Consulta',
          serviceType: 'general',
          modality: AppointmentModality.remote,
          location: 'Online',
          priority: AppointmentPriority.urgent,
          clientId: 'client-1',
          clientName: 'María',
          clientPhone: '555',
          assignedUserId: 'user-1',
          assignedUserName: 'Ana',
          createdByUserId: 'user-2',
          startAt: 1000,
          endAt: 2000,
          status: AppointmentStatus.cancelled,
          confirmedAt: 900,
          cancelledReason: 'Motivo',
          notes: 'Nota',
          internalNotes: 'Interna',
          sourceRequestId: 'req-1',
          rrule: 'FREQ=WEEKLY',
          recurrenceSeriesId: 'series-1',
          recurrenceExceptionDates: [1500],
          isRecurrenceException: true,
          originalStartAt: 1000,
        ).toJson(),
      );

      expect(
        requiredOf('AppointmentInDb'),
        containsAll([
          'id',
          'reason',
          'clientId',
          'clientName',
          'clientPhone',
          'assignedUserId',
          'assignedUserName',
          'createdByUserId',
          'startAt',
          'endAt',
          'createdAt',
        ]),
      );
      expect(
        requiredOf('CreateAppointment'),
        containsAll([
          'reason',
          'clientId',
          'clientName',
          'clientPhone',
          'assignedUserId',
          'assignedUserName',
          'createdByUserId',
          'startAt',
          'endAt',
        ]),
      );
      expect(requiredOf('UpdateAppointment'), isEmpty);
    });

    test('AppointmentRequestInDb / Create / Update cubren los campos Dart', () {
      expectSchemaCovers(
        'AppointmentRequestInDb',
        AppointmentRequestInDb.fromJson(sampleAppointmentRequestJson).toJson(),
      );

      expectSchemaCovers(
        'CreateAppointmentRequest',
        const CreateAppointmentRequest(
          requesterName: 'Carlos',
          phone: '555',
          reason: 'Consulta',
          preferredStartAt: 1000,
          preferredUserId: 'user-1',
          status: AppointmentRequestStatus.pending,
          resolvedAppointmentId: 'appt-1',
          resolvedClientId: 'client-1',
          resolvedByUserId: 'user-2',
          resolvedAt: 2000,
          rejectionReason: 'Motivo',
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateAppointmentRequest',
        const UpdateAppointmentRequest(
          requesterName: 'Carlos',
          phone: '555',
          reason: 'Consulta',
          preferredStartAt: 1000,
          preferredUserId: 'user-1',
          status: AppointmentRequestStatus.approved,
          resolvedAppointmentId: 'appt-1',
          resolvedClientId: 'client-1',
          resolvedByUserId: 'user-2',
          resolvedAt: 2000,
          rejectionReason: 'Motivo',
        ).toJson(),
      );

      expect(
        requiredOf('AppointmentRequestInDb'),
        containsAll(['id', 'requesterName', 'phone', 'reason', 'createdAt']),
      );
      expect(
        requiredOf('CreateAppointmentRequest'),
        containsAll(['requesterName', 'phone', 'reason']),
      );
      expect(requiredOf('UpdateAppointmentRequest'), isEmpty);
    });

    test('AppSettingInDb / UpdateAppSetting cubren los campos Dart', () {
      expectSchemaCovers('AppSettingInDb', AppSettingModel.defaults.toJson());

      expectSchemaCovers(
        'PriceLabelsSettings',
        PriceLabelsSettings.defaults.toJson(),
      );

      expectSchemaCovers(
        'UpdatePriceLabelsSettings',
        const UpdatePriceLabelsSettings(
          price1: 'Uno',
          price2: 'Dos',
          price3: 'Tres',
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateAppSetting',
        const UpdateAppSetting(
          generalChatId: '-100123',
          enableProductsModule: true,
          enableBillingModule: false,
          allowNegativeStock: true,
          currency: AppCurrency.mxn,
          currencySymbol: r'MX$',
          secondaryCurrency: AppCurrency.eur,
          secondaryCurrencySymbol: '€',
          exchangeRate: 17.5,
          showInvoiceTotalInSecondaryCurrency: true,
          allowSecondaryCurrencyPayment: true,
          taxIdLabel: 'RFC',
          taxName: 'Impuesto',
          taxRate: 16.0,
          useMixedPayments: true,
          useBankAccounts: true,
          useDiscounts: true,
          useAbonoReceivedAmount: true,
          roundUpInvoiceTotals: true,
          companyLogoUrl: 'https://example.com/logo.png',
          priceLabels: UpdatePriceLabelsSettings(
            price1: 'Uno',
            price2: 'Dos',
            price3: 'Tres',
          ),
        ).toJson(),
      );

      expect(requiredOf('AppSettingInDb'), contains('createdAt'));
      expect(requiredOf('UpdateAppSetting'), isEmpty);
    });

    test('BankAccountInDb / Create / Update cubren los campos Dart', () {
      const create = CreateBankAccount(
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        countryCode: 'HN',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
        accountNumber: '741234567',
        isActive: true,
      );
      expectSchemaCovers('CreateBankAccount', create.toJson());

      expectSchemaCovers(
        'UpdateBankAccount',
        const UpdateBankAccount(
          bankCode: 'HN_BAC',
          bankName: 'BAC Credomatic Honduras',
          countryCode: 'HN',
          accountName: 'BAC Ventas POS',
          holderName: 'Inversiones Neptuno S.A.',
          accountNumber: '741234567',
          isActive: false,
        ).toJson(),
      );

      const snapshot = BankAccountSnapshot(
        id: 'ba-1',
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
        accountNumber: '741234567',
      );
      expect(snapshot.toJson()['id'], 'ba-1');

      final account = BankAccountInDb(
        id: 'ba-1',
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        countryCode: 'HN',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
        accountNumber: '741234567',
        isActive: true,
        searchPrefixes: ['bac'],
        createdAt: 1,
        updatedAt: 2,
        isDeleted: false,
        deletedAt: null,
      );
      expectSchemaCovers('BankAccountInDb', account.toJson());

      expect(
        propertiesOf('CreateBankAccount'),
        containsAll([
          'bankCode',
          'bankName',
          'countryCode',
          'accountName',
          'holderName',
          'accountNumber',
          'isActive',
        ]),
      );
      expect(
        propertiesOf('UpdateBankAccount'),
        containsAll([
          'bankCode',
          'bankName',
          'countryCode',
          'accountName',
          'holderName',
          'accountNumber',
          'isActive',
        ]),
      );
      expect(
        propertiesOf('BankAccountInDb'),
        containsAll([
          'id',
          'bankCode',
          'bankName',
          'countryCode',
          'accountName',
          'holderName',
          'accountNumber',
          'isActive',
          'searchPrefixes',
          'createdAt',
          'updatedAt',
          'isDeleted',
          'deletedAt',
        ]),
      );
      expect(
        requiredOf('BankAccountInDb'),
        containsAll([
          'id',
          'bankCode',
          'bankName',
          'accountName',
          'holderName',
          'createdAt',
        ]),
      );
      expect(
        requiredOf('CreateBankAccount'),
        containsAll([
          'bankCode',
          'bankName',
          'accountName',
          'holderName',
        ]),
      );
      expect(requiredOf('UpdateBankAccount'), isEmpty);
    });

    test('ProductInDb / Create / Update cubren los campos Dart', () {
      final product = ProductInDb(
        id: 'p1',
        name: 'Crema',
        description: 'Crema corporal',
        code: 'P1',
        altCode: '750123',
        productType: ProductType.item,
        brandName: 'Natural',
        unitName: 'unidad',
        categoryName: 'Cremas',
        tags: ['piel'],
        hasIva: true,
        isActive: true,
        durationMinutes: 10,
        mainImage: 'https://cdn/main.jpg',
        extraImages: ['https://cdn/extra.jpg'],
        account: const ProductAccount(
          cost: 100,
          quantity: 5,
          price1: 200,
          price2: 180,
          price3: 160,
        ),
        searchPrefixes: ['c', 'cr'],
        createdAt: 1700000000000,
        updatedAt: 1700000001000,
      );

      expectSchemaCovers('ProductInDb', product.toJson());

      expectSchemaCovers(
        'ProductAccount',
        const ProductAccount(
          cost: 100,
          quantity: 5,
          price1: 200,
          price2: 180,
          price3: 160,
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateProductAccount',
        const UpdateProductAccount(
          cost: 100,
          quantity: 5,
          price1: 200,
          price2: 180,
          price3: 160,
        ).toJson(),
      );

      expectSchemaCovers(
        'CreateProduct',
        const CreateProduct(
          name: 'Crema',
          description: 'Crema corporal',
          code: 'P1',
          altCode: '750123',
          productType: ProductType.item,
          brandName: 'Natural',
          unitName: 'unidad',
          categoryName: 'Cremas',
          tags: ['piel'],
          hasIva: true,
          isActive: true,
          durationMinutes: 10,
          mainImage: 'https://cdn/main.jpg',
          extraImages: ['https://cdn/extra.jpg'],
          account: ProductAccount(
            cost: 100,
            quantity: 5,
            price1: 200,
            price2: 180,
            price3: 160,
          ),
        ).toJson(),
      );

      expectSchemaCovers(
        'UpdateProduct',
        const UpdateProduct(
          name: 'Crema',
          description: 'Crema corporal',
          code: 'P1',
          altCode: '750123',
          productType: ProductType.item,
          brandName: 'Natural',
          unitName: 'unidad',
          categoryName: 'Cremas',
          tags: ['piel'],
          hasIva: true,
          isActive: true,
          durationMinutes: 10,
          mainImage: 'https://cdn/main.jpg',
          extraImages: ['https://cdn/extra.jpg'],
          account: UpdateProductAccount(
            cost: 100,
            quantity: 5,
            price1: 200,
            price2: 180,
            price3: 160,
          ),
        ).toJson(),
      );

      expect(propertiesOf('AdjustStockRequest'), contains('delta'));
      expect(propertiesOf('ProductsByIdsRequest'), contains('productIds'));
      expect(
        propertiesOf('ListResponse_ProductInDb_'),
        containsAll(['count', 'data']),
      );
      expect(
        requiredOf('ProductInDb'),
        containsAll(['id', 'name', 'createdAt']),
      );
      expect(requiredOf('CreateProduct'), contains('name'));
      expect(requiredOf('UpdateProduct'), isEmpty);
    });

    test('ProductAccountInDb usa la clave natural producto+sucursal', () {
      expect(
        propertiesOf('ProductAccountInDb'),
        containsAll([
          'productId',
          'branchId',
          'quantity',
          'cost',
          'price1',
          'price2',
          'price3',
          'createdAt',
          'updatedAt',
          'isDeleted',
        ]),
      );
      expect(propertiesOf('ProductAccountInDb'), isNot(contains('id')));
      expect(
        requiredOf('ProductAccountInDb'),
        containsAll(['productId', 'branchId', 'createdAt']),
      );

      final properties =
          schema('ProductAccountInDb')['properties'] as Map<String, dynamic>;
      for (final field in ['cost', 'price1', 'price2', 'price3']) {
        final definition = properties[field] as Map<String, dynamic>;
        expect(definition['minimum'], 0, reason: field);
      }
      // Billing may oversell, so read models accept negative stock. The manual
      // update input keeps the zero floor.
      expect(
        (properties['quantity'] as Map<String, dynamic>).containsKey(
          'minimum',
        ),
        isFalse,
      );
      final updateQuantity =
          (schema('UpdateProductAccount')['properties']
                  as Map<String, dynamic>)['quantity']
              as Map<String, dynamic>;
      final updateVariants = updateQuantity['anyOf'] as List<dynamic>;
      expect((updateVariants.first as Map<String, dynamic>)['minimum'], 0);
    });

    test(
      'InvoiceInDb / Create / Update y modelos comunes cubren el contrato',
      () {
        const productItem = ProductItem(
          id: 'p1',
          name: 'Crema',
          code: 'P1',
          unitName: 'unidad',
          brandName: 'Natural',
          categoryName: 'Cremas',
          tags: ['piel'],
          productType: ProductType.item,
          mainImage: 'https://cdn/main.jpg',
          hasIva: true,
        );

        const paymentDetail = PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 1500,
          exchangeRate: 1,
          changeAmount: 500,
        );

        const bankAccountSnapshot = BankAccountSnapshot(
          id: 'ba-1',
          bankCode: 'HN_BAC',
          bankName: 'BAC Credomatic Honduras',
          accountName: 'BAC Ventas POS',
          holderName: 'Inversiones Neptuno S.A.',
          accountNumber: '741234567',
        );

        const mixedPart = MixedPaymentPart(
          method: MixedPaymentMethod.card,
          amount: 1000,
          bankReference: 'REF-1',
          paymentDetail: paymentDetail,
          bankAccountId: 'ba-1',
          bankAccountSnapshot: bankAccountSnapshot,
        );

        const saleItem = SaleItem(
          product: productItem,
          selectedPrice: 1,
          quantity: 2,
          cost: 100,
          price: 500,
          subTotal: 1000,
          discountType: DiscountType.amount,
          discountValue: 50,
          totalDiscount: 50,
          iva: 150,
          total: 1100,
          invoiceItemIndex: 0,
        );

        const clientInfo = ClientInfo(
          id: 'c1',
          fullName: 'Ana Pérez',
          phone: '555',
          email: 'ana@example.com',
        );

        const userInfo = UserInfo(
          id: 'u1',
          username: 'ana',
          fullName: 'Ana Pérez',
        );

        final invoice = InvoiceInDb(
          id: 'i1',
          docNumber: 'FAC-000001',
          clientId: 'c1',
          clientInfo: clientInfo,
          createdBy: userInfo,
          appointmentId: 'a1',
          saleItems: const [saleItem],
          description: 'Factura',
          status: InvoiceStatus.completed,
          financialStatus: FinancialStatus.partiallyPaid,
          paymentType: PaymentType.mixed,
          bankReference: 'REF-1',
          bankAccountId: 'ba-1',
          bankAccountSnapshot: bankAccountSnapshot,
          paymentDetail: paymentDetail,
          mixedPayments: const [mixedPart],
          discountType: DiscountType.percentage,
          discountValue: 10,
          itemDiscounts: 50,
          invoiceDiscount: 100,
          subTotal: 1000,
          totalIva: 150,
          totalCost: 200,
          total: 1050,
          amountPaid: 500,
          paidAt: 1,
          completedAt: 2,
          cancelledAt: 3,
          cancellationReason: 'Motivo',
          completedBy: userInfo,
          cancelledBy: userInfo,
          searchPrefixes: ['f', 'fa'],
          createdAt: 4,
          updatedAt: 5,
        );

        expectSchemaCovers('InvoiceInDb', invoice.toJson());

        expectSchemaCovers(
          'CreateInvoice',
          const CreateInvoice(
            clientId: 'c1',
            appointmentId: 'a1',
            saleItems: [saleItem],
            description: 'Factura',
            status: InvoiceStatus.draft,
            paymentType: PaymentType.card,
            bankReference: 'REF-1',
            bankAccountId: 'ba-1',
            paymentDetail: paymentDetail,
            mixedPayments: [mixedPart],
            discountType: DiscountType.amount,
            discountValue: 50,
          ).toJson(),
        );

        expectSchemaCovers(
          'UpdateInvoice',
          const UpdateInvoice(
            clientId: 'c1',
            appointmentId: 'a1',
            saleItems: [saleItem],
            description: 'Factura',
            paymentType: PaymentType.card,
            bankReference: 'REF-1',
            bankAccountId: 'ba-1',
            paymentDetail: paymentDetail,
            mixedPayments: [mixedPart],
            discountType: DiscountType.percentage,
            discountValue: 10,
          ).toJson(),
        );

        expectSchemaCovers('SaleItem', saleItem.toJson());
        expectSchemaCovers('ProductItem', productItem.toJson());
        expectSchemaCovers('PaymentDetail', paymentDetail.toJson());
        expectSchemaCovers('MixedPaymentPart', mixedPart.toJson());
        expectSchemaCovers('ClientInfo', clientInfo.toJson());
        expectSchemaCovers('UserInfo', userInfo.toJson());
        expect(
          propertiesOf('MixedPaymentPart'),
          containsAll(['bankAccountId', 'bankAccountSnapshot']),
        );
        expect(
          propertiesOf('InvoiceInDb'),
          containsAll(['bankAccountId', 'bankAccountSnapshot']),
        );
        expect(propertiesOf('CreateInvoice'), contains('bankAccountId'));
        expect(
          propertiesOf('CreateInvoice'),
          isNot(contains('bankAccountSnapshot')),
        );
        expect(propertiesOf('UpdateInvoice'), contains('bankAccountId'));
        expect(propertiesOf('CancelDocumentRequest'), contains('reason'));
        expect(
          propertiesOf('ListResponse_InvoiceInDb_'),
          containsAll(['count', 'data']),
        );
        expect(
          requiredOf('InvoiceInDb'),
          containsAll([
            'clientId',
            'id',
            'docNumber',
            'clientInfo',
            'createdBy',
            'createdAt',
          ]),
        );
        expect(requiredOf('CreateInvoice'), contains('clientId'));
        expect(requiredOf('UpdateInvoice'), isEmpty);
      },
    );

    test(
      'ReceiptInDb / CreateReceipt y modelos de recibo cubren el contrato',
      () {
        const appliedInvoice = AppliedInvoice(
          invoiceId: 'inv-1',
          docNumber: 'FAC-000001',
          amountApplied: 1500,
        );

        const paymentDetail = PaymentDetail(
          paidCurrency: 'NIO',
          tenderedAmount: 2000,
          exchangeRate: 1,
          changeAmount: 500,
        );

        const clientInfo = ClientInfo(
          id: 'c1',
          fullName: 'María López',
          phone: '555',
          email: 'maria@example.com',
        );

        const userInfo = UserInfo(
          id: 'u1',
          username: 'ana',
          fullName: 'Ana Pérez',
        );

        expectSchemaCovers('AppliedInvoice', appliedInvoice.toJson());

        const bankAccountSnapshot = BankAccountSnapshot(
          id: 'ba-1',
          bankCode: 'HN_BAC',
          bankName: 'BAC Credomatic Honduras',
          accountName: 'BAC Ventas POS',
          holderName: 'Inversiones Neptuno S.A.',
          accountNumber: '741234567',
        );

        expectSchemaCovers(
          'CreateReceipt',
          const CreateReceipt(
            clientId: 'c1',
            appliedInvoices: [appliedInvoice],
            paymentMethod: PaymentMethod.transfer,
            bankReference: 'REF-1',
            bankAccountId: 'ba-1',
            paymentDetail: paymentDetail,
            total: 1500,
          ).toJson(),
        );

        final receipt = ReceiptInDb(
          id: 'rec-1',
          docNumber: 'REC-000001',
          clientId: 'c1',
          clientInfo: clientInfo,
          appliedInvoices: const [appliedInvoice],
          paymentMethod: PaymentMethod.card,
          bankReference: 'REF-1',
          bankAccountId: 'ba-1',
          bankAccountSnapshot: bankAccountSnapshot,
          paymentDetail: paymentDetail,
          total: 1500,
          isMixedPayment: true,
          createdBy: userInfo,
          cancelledAt: 2,
          cancelledBy: userInfo,
          cancellationReason: 'Motivo',
          searchPrefixes: ['rec', 'mar'],
          createdAt: 1,
          updatedAt: 3,
          isDeleted: false,
          deletedAt: null,
        );

        expectSchemaCovers('ReceiptInDb', receipt.toJson());

        expectSchemaCovers(
          'ReceiptTotals',
          const ReceiptTotals(count: 2, total: 3500).toJson(),
        );

        expectSchemaCovers(
          'ReceiptPaymentMethodTotal',
          const ReceiptPaymentMethodTotal(
            paymentMethod: PaymentMethod.cash,
            count: 2,
            total: 3500,
          ).toJson(),
        );

        expect(
          requiredOf('ReceiptInDb'),
          containsAll([
            'clientId',
            'paymentMethod',
            'total',
            'id',
            'docNumber',
            'clientInfo',
            'createdBy',
            'createdAt',
          ]),
        );
        expect(
          requiredOf('CreateReceipt'),
          containsAll(['clientId', 'paymentMethod', 'total']),
        );
        expect(
          requiredOf('AppliedInvoice'),
          containsAll(['invoiceId', 'docNumber', 'amountApplied']),
        );
        expect(propertiesOf('ReceiptTotals'), containsAll(['count', 'total']));
        expect(
          requiredOf('ReceiptPaymentMethodTotal'),
          contains('paymentMethod'),
        );
        expect(
          propertiesOf('ReceiptInDb'),
          containsAll(['bankAccountId', 'bankAccountSnapshot']),
        );
        expect(propertiesOf('CreateReceipt'), contains('bankAccountId'));
        expect(
          propertiesOf('CreateReceipt'),
          isNot(contains('bankAccountSnapshot')),
        );
      },
    );

    test(
      'DevolutionInDb / CreateDevolution / UpdateDevolution cubren el contrato',
      () {
        const saleItem = SaleItem(
          product: ProductItem(
            id: 'p1',
            name: 'Crema',
            code: 'P1',
            productType: ProductType.item,
            hasIva: true,
          ),
          selectedPrice: 1,
          quantity: 2,
          cost: 100,
          price: 500,
          subTotal: 1000,
          total: 1000,
        );

        const clientInfo = ClientInfo(
          id: 'c1',
          fullName: 'María López',
          phone: '555',
          email: 'maria@example.com',
        );

        const userInfo = UserInfo(
          id: 'u1',
          username: 'ana',
          fullName: 'Ana Pérez',
        );

        expectSchemaCovers(
          'CreateDevolution',
          const CreateDevolution(
            clientId: 'c1',
            originalInvoiceId: 'inv-1',
            returnedItems: [saleItem],
            description: 'Producto dañado',
            status: DevolutionStatus.pending,
          ).toJson(),
        );

        // El PATCH del backend solo acepta `returnedItems` y `description`.
        expectSchemaCovers(
          'UpdateDevolution',
          const UpdateDevolution(
            returnedItems: [saleItem],
            description: 'Actualizada',
          ).toJson(),
        );

        final devolution = DevolutionInDb(
          id: 'dev-1',
          docNumber: 'DEV-000001',
          clientId: 'c1',
          clientInfo: clientInfo,
          originalInvoiceId: 'inv-1',
          originalInvoiceDocNumber: 'FAC-000001',
          returnedItems: const [saleItem],
          description: 'Producto dañado',
          status: DevolutionStatus.completed,
          totalCost: 200,
          total: 1000,
          createdBy: userInfo,
          completedAt: 3,
          completedBy: userInfo,
          cancelledAt: 4,
          cancelledBy: userInfo,
          cancellationReason: 'Motivo',
          searchPrefixes: ['dev', 'fac'],
          createdAt: 1,
          updatedAt: 4,
          isDeleted: false,
        );

        expectSchemaCovers('DevolutionInDb', devolution.toJson());

        expect(
          requiredOf('DevolutionInDb'),
          containsAll([
            'clientId',
            'clientInfo',
            'originalInvoiceId',
            'originalInvoiceDocNumber',
            'id',
            'docNumber',
            'createdBy',
            'createdAt',
          ]),
        );
        expect(
          requiredOf('CreateDevolution'),
          containsAll(['clientId', 'originalInvoiceId']),
        );
        expect(requiredOf('UpdateDevolution'), isEmpty);
      },
    );

    test(
      'CashMovementInDb / Create / Update y totales cubren el contrato',
      () {
        const userInfo = UserInfo(
          id: 'u1',
          username: 'ana',
          fullName: 'Ana Pérez',
        );

        // `CashMovementType` no es un schema propio en OpenAPI: viaja como
        // `enum` inline en `CreateCashMovement` y `CashMovementInDb`.
        for (final schemaName in ['CreateCashMovement', 'CashMovementInDb']) {
          final typeProperty =
              schema(schemaName)['properties']['type'] as Map<String, dynamic>;
          expect(
            (typeProperty['enum'] as List<dynamic>).cast<String>(),
            containsAll(['in', 'out']),
            reason: '$schemaName.type debe aceptar in/out',
          );
        }
        expect(CashMovementType.cashIn.apiValue, 'in');
        expect(CashMovementType.cashOut.apiValue, 'out');

        // El payload de creación no envía `createdBy` ni `docNumber`.
        final createJson = const CreateCashMovement(
          type: CashMovementType.cashIn,
          amount: 1500,
          reason: 'Fondo inicial',
        ).toJson();
        expect(createJson.keys, containsAll(['type', 'amount', 'reason']));
        expect(createJson.containsKey('createdBy'), isFalse);
        expect(createJson.containsKey('docNumber'), isFalse);
        expectSchemaCovers('CreateCashMovement', createJson);

        // El PATCH del backend solo acepta `reason`.
        expectSchemaCovers(
          'UpdateCashMovement',
          const UpdateCashMovement(reason: 'Corrección').toJson(),
        );

        final movement = CashMovementInDb(
          id: 'cm-1',
          docNumber: 'MOV-000001',
          type: CashMovementType.cashOut,
          amount: 2500,
          reason: 'Compra de insumos',
          createdBy: userInfo,
          searchPrefixes: ['MOV', 'compra'],
          createdAt: 1,
          updatedAt: 2,
          isDeleted: false,
          deletedAt: null,
        );

        expectSchemaCovers('CashMovementInDb', movement.toJson());

        final totalsJson = const CashMovementTotals(
          totalIn: 5000,
          totalOut: 2000,
          netBalance: 3000,
          countIn: 3,
          countOut: 2,
          count: 5,
        ).toJson();
        expectSchemaCovers('CashMovementTotals', totalsJson);
        expect(totalsJson.keys, hasLength(6));

        expect(
          propertiesOf('CreateCashMovement'),
          containsAll(['type', 'amount', 'reason']),
        );
        expect(propertiesOf('UpdateCashMovement'), contains('reason'));
        expect(
          propertiesOf('CashMovementInDb'),
          containsAll([
            'id',
            'docNumber',
            'type',
            'amount',
            'reason',
            'createdBy',
            'searchPrefixes',
            'createdAt',
            'updatedAt',
            'isDeleted',
            'deletedAt',
          ]),
        );
        expect(
          propertiesOf('CashMovementTotals'),
          containsAll([
            'totalIn',
            'totalOut',
            'netBalance',
            'countIn',
            'countOut',
            'count',
          ]),
        );

        expect(
          requiredOf('CashMovementInDb'),
          containsAll([
            'id',
            'type',
            'amount',
            'reason',
            'createdBy',
            'createdAt',
          ]),
        );
        expect(
          requiredOf('CreateCashMovement'),
          containsAll(['type', 'amount', 'reason']),
        );
        expect(requiredOf('UpdateCashMovement'), isEmpty);
      },
    );

    test('Reportes de facturas cubren los campos Dart', () {
      expectSchemaCovers(
        'InvoiceTotals',
        const InvoiceTotals(
          count: 2,
          total: 3000,
          totalCost: 1200,
          amountPaid: 2500,
          totalRemaining: 500,
        ).toJson(),
      );

      expectSchemaCovers(
        'InvoicePaymentTypeTotal',
        const InvoicePaymentTypeTotal(
          paymentType: PaymentType.card,
          count: 2,
          total: 3000,
        ).toJson(),
      );

      expectSchemaCovers(
        'ProductSalesSummary',
        const ProductSalesSummary(
          productId: 'p1',
          name: 'Crema',
          quantity: 3,
          total: 1500,
          totalCost: 600,
        ).toJson(),
      );

      expectSchemaCovers(
        'ProductSalesTotal',
        const ProductSalesTotal(
          productId: 'p1',
          name: 'Crema',
          quantity: 3,
          total: 1500,
          totalCost: 600,
        ).toJson(),
      );

      expect(
        propertiesOf('InvoiceTotals'),
        containsAll([
          'count',
          'total',
          'totalCost',
          'amountPaid',
          'totalRemaining',
        ]),
      );
      expect(requiredOf('InvoicePaymentTypeTotal'), contains('paymentType'));
      expect(requiredOf('ProductSalesSummary'), contains('productId'));
      expect(requiredOf('ProductSalesTotal'), contains('productId'));
    });

    test('Approve/Reject/Result cubren los campos Dart', () {
      expectSchemaCovers(
        'ApproveAppointmentRequest',
        const ApproveAppointmentRequest(
          assignedUserId: 'user-1',
          startAt: 1000,
          endAt: 2000,
          clientId: 'client-1',
          title: 'Título',
          serviceType: 'general',
          modality: AppointmentModality.remote,
          location: 'Online',
          priority: AppointmentPriority.urgent,
          notes: 'Nota',
          internalNotes: 'Interna',
          rrule: 'FREQ=WEEKLY',
          recurrenceSeriesId: 'series-1',
          recurrenceExceptionDates: [1500],
          isRecurrenceException: true,
          originalStartAt: 1000,
        ).toJson(),
      );

      expectSchemaCovers(
        'RejectAppointmentRequest',
        const RejectAppointmentRequest(rejectionReason: 'Sin cupo').toJson(),
      );

      expect(
        requiredOf('ApproveAppointmentRequest'),
        containsAll(['assignedUserId', 'startAt', 'endAt']),
      );
      expect(
        requiredOf('RejectAppointmentRequest'),
        contains('rejectionReason'),
      );
      expect(
        propertiesOf('ApproveAppointmentRequestResult'),
        containsAll(['appointment', 'client', 'request']),
      );
      expect(
        requiredOf('ApproveAppointmentRequestResult'),
        containsAll(['appointment', 'client', 'request']),
      );
    });
  });

  group('Schemas de auth', () {
    test('LoginAttempt / LoginResponse usan los campos Dart', () {
      expectSchemaCovers(
        'LoginAttempt',
        const LoginAttempt(
          id: 'user-1',
          username: 'ana',
          email: 'ana@example.com',
          phone: '555',
          password: 'secret',
        ).toJson(),
      );

      expect(
        propertiesOf('LoginResponse'),
        containsAll(['user', 'token', 'refreshToken']),
      );
      expect(
        requiredOf('LoginResponse'),
        containsAll(['user', 'token', 'refreshToken']),
      );
      expect(schema('LoginResponse')['properties']['user'], isA<Map>());
    });

    test('RefreshToken y CheckUser usan los campos Dart', () {
      expectSchemaCovers(
        'RefreshTokenRequest',
        const RefreshTokenRequest(refreshToken: 'refresh-1').toJson(),
      );
      expectSchemaCovers('RefreshTokenResponse', const {
        'token': 'access-1',
        'refreshToken': 'refresh-1',
      });
      expectSchemaCovers(
        'CheckUserRequest',
        const CheckUserRequest(token: 'access-1').toJson(),
      );
      expectSchemaCovers('CheckUserResponse', const {'status': 'active'});

      expect(requiredOf('RefreshTokenRequest'), contains('refreshToken'));
      expect(
        requiredOf('RefreshTokenResponse'),
        containsAll(['token', 'refreshToken']),
      );
      expect(requiredOf('CheckUserRequest'), contains('token'));
      expect(requiredOf('CheckUserResponse'), contains('status'));
    });
  });
}
