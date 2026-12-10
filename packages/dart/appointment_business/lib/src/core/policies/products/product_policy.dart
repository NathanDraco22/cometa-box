import '../../../domain/models/app_setting/app_setting.dart';
import '../../../domain/models/product_model/product_model.dart';
import '../common/policy_decision.dart';

/// Decisiones puras sobre un producto y su inventario.
///
/// Espeja `core/policies/products/product_policy.py`: solo los productos
/// físicos (`item`) llevan inventario y requieren el módulo de productos
/// habilitado en `AppSettings`.
final class ProductPolicy {
  const ProductPolicy({
    this.productType = ProductType.item,
    this.quantity = 0,
    this.cost = 0,
    this.price1 = 0,
    this.price2 = 0,
    this.price3 = 0,
  });

  final ProductType productType;
  final int quantity;
  final int cost;
  final int price1;
  final int price2;
  final int price3;

  bool tracksInventory() => productType.tracksInventory;

  int effectiveQuantity(int quantity) => tracksInventory() ? quantity : 0;

  PolicyDecision validateCreation(AppSettingModel settings) {
    if (productType == ProductType.item && !settings.enableProductsModule) {
      return const PolicyDecision.deny(
        code: 'PRODUCTS_MODULE_DISABLED',
        reason: 'El módulo de productos físicos está desactivado.',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision validateStockAdjustment(int delta) {
    if (!tracksInventory()) {
      return const PolicyDecision.deny(
        code: 'PRODUCT_NOT_INVENTORY',
        reason: 'Solo los productos con inventario permiten ajustar stock.',
      );
    }
    if (quantity + delta < 0) {
      return const PolicyDecision.deny(
        code: 'INSUFFICIENT_STOCK',
        reason: 'El stock resultante no puede ser negativo.',
      );
    }
    return const PolicyDecision.allow();
  }

  int priceForLevel(int level) {
    switch (level) {
      case 1:
        return price1;
      case 2:
        return price2;
      case 3:
        return price3;
      default:
        return 0;
    }
  }
}
