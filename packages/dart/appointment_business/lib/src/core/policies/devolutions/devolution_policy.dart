import '../../../domain/models/common/common.dart';
import '../../../domain/models/devolution_model/devolution_model.dart';
import '../../../domain/models/invoice_model/invoice_model.dart';
import '../../../domain/models/product_model/product_model.dart';
import '../common/policy_decision.dart';

/// Decisiones puras sobre una devolución directa.
///
/// Espeja `core/policies/devolutions/devolution_policy.py`.
final class DevolutionPolicy {
  const DevolutionPolicy({this.status = DevolutionStatus.pending});

  final String status;

  /// Valida que los ítems devueltos existan en la factura y no superen lo
  /// vendido menos lo ya devuelto en devoluciones completadas.
  ///
  /// [previouslyReturnedByProduct] está indexado por `productId` y contiene las
  /// cantidades ya devueltas por devoluciones `completed` de la misma factura.
  static PolicyDecision validateItems({
    required InvoiceInDb invoice,
    required List<SaleItem> returnedItems,
    Map<String, int> previouslyReturnedByProduct = const {},
  }) {
    if (invoice.status != InvoiceStatus.completed) {
      return const PolicyDecision.deny(
        code: 'DEVOLUTION_INVOICE_NOT_COMPLETED',
        reason: 'Solo se pueden devolver ítems de una factura completada.',
      );
    }

    if (returnedItems.isEmpty) {
      return const PolicyDecision.deny(
        code: 'DEVOLUTION_EMPTY_ITEMS',
        reason: 'La devolución debe incluir al menos un ítem.',
      );
    }

    final soldByProduct = <String, int>{};
    for (final item in invoice.saleItems) {
      final productId = item.product.id;
      if (productId.isEmpty) continue;
      soldByProduct[productId] =
          (soldByProduct[productId] ?? 0) + item.quantity;
    }

    final requestedByProduct = <String, int>{};
    for (final item in returnedItems) {
      final productId = item.product.id;
      if (productId.isEmpty || item.quantity <= 0) {
        return const PolicyDecision.deny(
          code: 'DEVOLUTION_QTY_EXCEEDS_SOLD',
          reason: 'Cada ítem devuelto debe existir en la factura y tener cantidad mayor a cero.',
        );
      }

      final sold = soldByProduct[productId];
      if (sold == null) {
        return const PolicyDecision.deny(
          code: 'DEVOLUTION_QTY_EXCEEDS_SOLD',
          reason: 'El producto devuelto no pertenece a la factura origen.',
        );
      }

      final requested = (requestedByProduct[productId] ?? 0) + item.quantity;
      requestedByProduct[productId] = requested;

      final previouslyReturned = previouslyReturnedByProduct[productId] ?? 0;
      if (requested + previouslyReturned > sold) {
        return const PolicyDecision.deny(
          code: 'DEVOLUTION_QTY_EXCEEDS_SOLD',
          reason: 'La cantidad a devolver supera la cantidad disponible para devolución.',
        );
      }
    }

    return const PolicyDecision.allow();
  }

  /// Alias camelCase del nombre Python `validate_devolution_items`.
  static PolicyDecision validateDevolutionItems({
    required InvoiceInDb invoice,
    required List<SaleItem> returnedItems,
    Map<String, int> previouslyReturnedByProduct = const {},
  }) {
    return validateItems(
      invoice: invoice,
      returnedItems: returnedItems,
      previouslyReturnedByProduct: previouslyReturnedByProduct,
    );
  }

  PolicyDecision canComplete() {
    if (status != DevolutionStatus.pending) {
      return const PolicyDecision.deny(
        code: 'DEVOLUTION_NOT_PENDING',
        reason: 'Solo se pueden completar devoluciones en estado pendiente.',
      );
    }
    return const PolicyDecision.allow();
  }

  PolicyDecision canCancel() {
    if (status == DevolutionStatus.cancelled) {
      return const PolicyDecision.deny(
        code: 'DEVOLUTION_ALREADY_CANCELLED',
        reason: 'La devolución ya se encuentra cancelada.',
      );
    }
    if (status == DevolutionStatus.pending ||
        status == DevolutionStatus.completed) {
      return const PolicyDecision.allow();
    }
    return const PolicyDecision.deny(
      code: 'DEVOLUTION_NOT_PENDING',
      reason: 'El estado de la devolución no permite cancelarla.',
    );
  }

  static bool shouldRestoreStock(SaleItem item) {
    return item.product.productType == ProductType.item;
  }
}
