import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  const settingsDisabled = AppSettingModel(enableProductsModule: false);
  const settingsEnabled = AppSettingModel(enableProductsModule: true);

  group('ProductPolicy inventario', () {
    test('item lleva inventario y service/nonInventory no', () {
      const item = ProductPolicy(productType: ProductType.item, quantity: 5);
      expect(item.tracksInventory(), isTrue);
      expect(item.effectiveQuantity(5), 5);

      const service = ProductPolicy(
        productType: ProductType.service,
        quantity: 5,
      );
      expect(service.tracksInventory(), isFalse);
      expect(service.effectiveQuantity(5), 0);

      const nonInventory = ProductPolicy(productType: ProductType.nonInventory);
      expect(nonInventory.tracksInventory(), isFalse);
      expect(nonInventory.effectiveQuantity(3), 0);
    });
  });

  group('ProductPolicy.validateCreation', () {
    test('item se deniega si el módulo está desactivado', () {
      const policy = ProductPolicy(productType: ProductType.item);
      final decision = policy.validateCreation(settingsDisabled);

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'PRODUCTS_MODULE_DISABLED');
      expect(
        decision.reason,
        'El módulo de productos físicos está desactivado.',
      );
    });

    test('item se permite con el módulo activo', () {
      final decision = const ProductPolicy(productType: ProductType.item)
          .validateCreation(settingsEnabled);

      expect(decision.allowed, isTrue);
    });

    test('service y nonInventory se permiten sin el módulo', () {
      expect(
        const ProductPolicy(productType: ProductType.service)
            .validateCreation(settingsDisabled)
            .allowed,
        isTrue,
      );
      expect(
        const ProductPolicy(productType: ProductType.nonInventory)
            .validateCreation(settingsDisabled)
            .allowed,
        isTrue,
      );
    });
  });

  group('ProductPolicy.validateStockAdjustment', () {
    test('permite dejar el stock en cero', () {
      final decision = const ProductPolicy(
        productType: ProductType.item,
        quantity: 5,
      ).validateStockAdjustment(-5);

      expect(decision.allowed, isTrue);
    });

    test('deniega stock resultante negativo', () {
      final decision = const ProductPolicy(
        productType: ProductType.item,
        quantity: 5,
      ).validateStockAdjustment(-6);

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'INSUFFICIENT_STOCK');
      expect(decision.reason, 'El stock resultante no puede ser negativo.');
    });

    test('deniega ajustes en productos sin inventario', () {
      final decision = const ProductPolicy(
        productType: ProductType.service,
        quantity: 5,
      ).validateStockAdjustment(1);

      expect(decision.isDenied, isTrue);
      expect(decision.code, 'PRODUCT_NOT_INVENTORY');
      expect(
        decision.reason,
        'Solo los productos con inventario permiten ajustar stock.',
      );
    });
  });

  group('ProductPolicy.priceForLevel', () {
    const policy = ProductPolicy(price1: 100, price2: 90, price3: 80);

    test('devuelve el precio del nivel solicitado', () {
      expect(policy.priceForLevel(1), 100);
      expect(policy.priceForLevel(2), 90);
      expect(policy.priceForLevel(3), 80);
    });

    test('niveles desconocidos devuelven 0', () {
      expect(policy.priceForLevel(0), 0);
      expect(policy.priceForLevel(4), 0);
    });
  });
}
