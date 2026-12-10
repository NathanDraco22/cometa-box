import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('ProductType', () {
    test('expone el valor de contrato y si lleva inventario', () {
      expect(ProductType.item.apiValue, 'item');
      expect(ProductType.item.tracksInventory, isTrue);

      expect(ProductType.nonInventory.apiValue, 'nonInventory');
      expect(ProductType.nonInventory.tracksInventory, isFalse);

      expect(ProductType.service.apiValue, 'service');
      expect(ProductType.service.tracksInventory, isFalse);
    });

    test('fromJson es case-insensitive y tolera snake_case', () {
      expect(ProductType.fromJson('item'), ProductType.item);
      expect(ProductType.fromJson('ITEM'), ProductType.item);
      expect(ProductType.fromJson('nonInventory'), ProductType.nonInventory);
      expect(ProductType.fromJson('NONINVENTORY'), ProductType.nonInventory);
      expect(ProductType.fromJson('non_inventory'), ProductType.nonInventory);
      expect(ProductType.fromJson('service'), ProductType.service);
    });

    test('fromJson usa el fallback ante null o valores desconocidos', () {
      expect(ProductType.fromJson(null), ProductType.item);
      expect(ProductType.fromJson('otro'), ProductType.item);
      expect(
        ProductType.fromJson('otro', fallback: ProductType.service),
        ProductType.service,
      );
    });
  });

  group('ProductAccount', () {
    test('valores por defecto y serialización', () {
      const account = ProductAccount();

      expect(account.cost, 0);
      expect(account.quantity, 0);
      expect(account.price1, 0);
      expect(account.price2, 0);
      expect(account.price3, 0);
      expect(account.toJson(), {
        'cost': 0,
        'quantity': 0,
        'price1': 0,
        'price2': 0,
        'price3': 0,
      });
    });

    test('permite quantity negativa por sobregiro de facturación', () {
      final account = ProductAccount.fromJson({
        'cost': 100,
        'quantity': -3,
        'price1': 200,
      });

      expect(account.quantity, -3);
      expect(account.toJson()['quantity'], -3);
      expect(
        account.copyWith(quantity: -5).quantity,
        -5,
      );

      final product = ProductInDb.fromJson({
        'id': 'p1',
        'name': 'Crema',
        'productType': 'item',
        'account': {'quantity': -2},
        'createdAt': 1,
      });
      expect(product.account.quantity, -2);
    });

    test('fromJson, copyWith y equidad', () {
      final account = ProductAccount.fromJson({
        'cost': 100,
        'quantity': 5,
        'price1': 200,
        'price2': 180,
        'price3': 160,
      });

      expect(account.cost, 100);
      expect(account.quantity, 5);
      expect(account.price1, 200);
      expect(account.price2, 180);
      expect(account.price3, 160);
      expect(
        account,
        const ProductAccount(
          cost: 100,
          quantity: 5,
          price1: 200,
          price2: 180,
          price3: 160,
        ),
      );
      expect(
        account.hashCode,
        const ProductAccount(
          cost: 100,
          quantity: 5,
          price1: 200,
          price2: 180,
          price3: 160,
        ).hashCode,
      );

      final updated = account.copyWith(quantity: 0, price3: 150);
      expect(updated.quantity, 0);
      expect(updated.price3, 150);
      expect(updated.cost, 100);
      expect(updated, isNot(account));
    });
  });

  group('CreateProduct', () {
    test('aplica los valores por defecto', () {
      const product = CreateProduct(name: 'Crema');

      expect(product.name, 'Crema');
      expect(product.description, isNull);
      expect(product.code, '');
      expect(product.altCode, '');
      expect(product.productType, ProductType.item);
      expect(product.brandName, '');
      expect(product.unitName, 'unidad');
      expect(product.categoryName, isNull);
      expect(product.tags, isEmpty);
      expect(product.hasIva, isFalse);
      expect(product.isActive, isTrue);
      expect(product.durationMinutes, isNull);
      expect(product.mainImage, '');
      expect(product.extraImages, isEmpty);
      expect(product.account, const ProductAccount());
      expect(product.tracksInventory, isTrue);
    });

    test('displayCode y effectiveQuantity', () {
      const withoutCode = CreateProduct(name: 'Servicio');
      expect(withoutCode.displayCode, '-');

      const withCode = CreateProduct(name: 'Servicio', code: 'SRV-1');
      expect(withCode.displayCode, 'SRV-1');
      expect(withCode.effectiveQuantity(8), 8);

      const service = CreateProduct(
        name: 'Corte',
        productType: ProductType.service,
      );
      expect(service.effectiveQuantity(8), 0);
    });

    test('fuerza quantity 0 para service y nonInventory', () {
      const service = CreateProduct(
        name: 'Corte',
        productType: ProductType.service,
        account: ProductAccount(quantity: 12, price1: 500),
      );
      expect(service.toJson()['account'], {
        'cost': 0,
        'quantity': 0,
        'price1': 500,
        'price2': 0,
        'price3': 0,
      });

      const nonInventory = CreateProduct(
        name: 'Shampoo de regalo',
        productType: ProductType.nonInventory,
        account: ProductAccount(quantity: 3),
      );
      expect(
        (nonInventory.toJson()['account'] as Map<String, dynamic>)['quantity'],
        0,
      );
    });

    test('conserva quantity para item', () {
      const item = CreateProduct(
        name: 'Crema',
        account: ProductAccount(quantity: 7),
      );
      expect((item.toJson()['account'] as Map<String, dynamic>)['quantity'], 7);
    });
  });

  group('UpdateProduct', () {
    test('solo envía campos no nulos', () {
      const update = UpdateProduct(
        name: 'Crema actualizada',
        code: 'P002',
        isActive: false,
        productType: ProductType.service,
      );

      expect(update.toJson(), {
        'name': 'Crema actualizada',
        'code': 'P002',
        'productType': 'service',
        'isActive': false,
      });
    });

    test('incluye account solo cuando tiene valores', () {
      const emptyAccount = UpdateProduct(
        name: 'Sin cambios de cuenta',
        account: UpdateProductAccount(),
      );
      expect(emptyAccount.toJson(), {'name': 'Sin cambios de cuenta'});

      const update = UpdateProduct(
        account: UpdateProductAccount(quantity: 15, price1: 250),
      );
      expect(update.toJson(), {
        'account': {'quantity': 15, 'price1': 250},
      });
    });
  });

  group('ProductInDb', () {
    final productJson = <String, dynamic>{
      'id': 'product-1',
      'name': 'Crema hidratante',
      'description': 'Crema para el cuerpo',
      'code': 'P001',
      'altCode': '7501234567890',
      'productType': 'item',
      'brandName': 'Natural',
      'unitName': 'unidad',
      'categoryName': 'Cremas',
      'tags': ['piel', 'hidratante'],
      'hasIva': true,
      'isActive': true,
      'durationMinutes': 15,
      'mainImage': 'https://cdn.example.com/main.jpg',
      'extraImages': ['https://cdn.example.com/extra.jpg'],
      'account': {
        'cost': 100,
        'quantity': 20,
        'price1': 200,
        'price2': 180,
        'price3': 160,
      },
      'searchPrefixes': ['c', 'cr', 'cre'],
      'createdAt': 1700000000000,
      'updatedAt': 1700000001000,
      'isDeleted': false,
    };

    test('roundtrip completo', () {
      final product = ProductInDb.fromJson(productJson);

      expect(product.id, 'product-1');
      expect(product.name, 'Crema hidratante');
      expect(product.description, 'Crema para el cuerpo');
      expect(product.code, 'P001');
      expect(product.altCode, '7501234567890');
      expect(product.productType, ProductType.item);
      expect(product.brandName, 'Natural');
      expect(product.unitName, 'unidad');
      expect(product.categoryName, 'Cremas');
      expect(product.tags, ['piel', 'hidratante']);
      expect(product.hasIva, isTrue);
      expect(product.isActive, isTrue);
      expect(product.durationMinutes, 15);
      expect(product.mainImage, 'https://cdn.example.com/main.jpg');
      expect(product.extraImages, ['https://cdn.example.com/extra.jpg']);
      expect(
        product.account,
        const ProductAccount(
          cost: 100,
          quantity: 20,
          price1: 200,
          price2: 180,
          price3: 160,
        ),
      );
      expect(product.searchPrefixes, ['c', 'cr', 'cre']);
      expect(product.createdAt, 1700000000000);
      expect(product.updatedAt, 1700000001000);
      expect(product.isDeleted, isFalse);
      expect(product.toJson(), productJson);
    });

    test('fromJson defensivo usa defaults', () {
      final product = ProductInDb.fromJson({'id': 'product-x'});

      expect(product.id, 'product-x');
      expect(product.name, '');
      expect(product.productType, ProductType.item);
      expect(product.unitName, 'unidad');
      expect(product.isActive, isTrue);
      expect(product.tags, isEmpty);
      expect(product.extraImages, isEmpty);
      expect(product.searchPrefixes, isEmpty);
      expect(product.account, const ProductAccount());
      expect(product.createdAt, 0);
      expect(product.updatedAt, isNull);
      expect(product.isDeleted, isFalse);
    });

    test('normaliza quantity 0 al leer service y nonInventory', () {
      final service = ProductInDb.fromJson({
        ...productJson,
        'productType': 'service',
        'account': {
          ...productJson['account'] as Map<String, dynamic>,
          'quantity': 9,
        },
      });

      expect(service.productType, ProductType.service);
      expect(service.account.quantity, 0);
      expect(service.tracksInventory, isFalse);
      expect(
        (service.toJson()['account'] as Map<String, dynamic>)['quantity'],
        0,
      );

      final nonInventory = ProductInDb.fromJson({
        ...productJson,
        'productType': 'nonInventory',
        'account': {
          ...productJson['account'] as Map<String, dynamic>,
          'quantity': 4,
        },
      });
      expect(nonInventory.account.quantity, 0);
    });
  });
}
