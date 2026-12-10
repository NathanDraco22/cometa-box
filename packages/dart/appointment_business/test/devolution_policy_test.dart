import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

SaleItem _saleItem(
  String productId, {
  int quantity = 1,
  ProductType productType = ProductType.item,
}) {
  return SaleItem(
    product: ProductItem(
      id: productId,
      name: productId,
      productType: productType,
    ),
    quantity: quantity,
    price: 100,
    subTotal: quantity * 100,
    total: quantity * 100,
  );
}

InvoiceInDb _invoice({
  String status = InvoiceStatus.completed,
  List<SaleItem>? saleItems,
}) {
  return InvoiceInDb(
    id: 'inv-1',
    clientId: 'client-1',
    status: status,
    saleItems: saleItems ?? [_saleItem('prod-1', quantity: 3)],
  );
}

void main() {
  group('DevolutionPolicy.validateItems', () {
    test('permite devolver ítems de una factura completada', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-1', quantity: 2)],
      );

      expect(decision.allowed, isTrue);
    });

    test('exige factura completada', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(status: InvoiceStatus.draft),
        returnedItems: [_saleItem('prod-1')],
      );

      expect(decision.code, 'DEVOLUTION_INVOICE_NOT_COMPLETED');
    });

    test('exige al menos un ítem', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: const [],
      );

      expect(decision.code, 'DEVOLUTION_EMPTY_ITEMS');
    });

    test('rechaza productos que no pertenecen a la factura', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-other')],
      );

      expect(decision.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
    });

    test('rechaza cantidades no positivas o vacías', () {
      final zero = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-1', quantity: 0)],
      );
      expect(zero.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');

      final emptyId = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('')],
      );
      expect(emptyId.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
    });

    test('rechaza devolver más de lo vendido', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-1', quantity: 4)],
      );

      expect(decision.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
    });

    test('agrega líneas repetidas del mismo producto', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [
          _saleItem('prod-1', quantity: 2),
          _saleItem('prod-1', quantity: 2),
        ],
      );

      expect(decision.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
    });

    test('considera lo ya devuelto por devoluciones completadas', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-1', quantity: 2)],
        previouslyReturnedByProduct: const {'prod-1': 2},
      );

      expect(decision.code, 'DEVOLUTION_QTY_EXCEEDS_SOLD');
    });

    test('permite exactamente el saldo pendiente', () {
      final decision = DevolutionPolicy.validateItems(
        invoice: _invoice(),
        returnedItems: [_saleItem('prod-1', quantity: 2)],
        previouslyReturnedByProduct: const {'prod-1': 1},
      );

      expect(decision.allowed, isTrue);
    });
  });

  group('DevolutionPolicy lifecycle', () {
    test('canComplete solo desde pending', () {
      expect(
        const DevolutionPolicy(status: DevolutionStatus.pending)
            .canComplete()
            .allowed,
        isTrue,
      );

      for (final status in [
        DevolutionStatus.completed,
        DevolutionStatus.cancelled,
      ]) {
        final decision = DevolutionPolicy(status: status).canComplete();
        expect(decision.code, 'DEVOLUTION_NOT_PENDING', reason: status);
      }
    });

    test('canCancel permite pending/completed y deniega cancelled', () {
      for (final status in [
        DevolutionStatus.pending,
        DevolutionStatus.completed,
      ]) {
        expect(
          DevolutionPolicy(status: status).canCancel().allowed,
          isTrue,
          reason: status,
        );
      }

      final decision = const DevolutionPolicy(
        status: DevolutionStatus.cancelled,
      ).canCancel();
      expect(decision.code, 'DEVOLUTION_ALREADY_CANCELLED');
    });

    test('solo los productos item restauran stock', () {
      expect(DevolutionPolicy.shouldRestoreStock(_saleItem('p1')), isTrue);
      expect(
        DevolutionPolicy.shouldRestoreStock(
          _saleItem('p1', productType: ProductType.service),
        ),
        isFalse,
      );
      expect(
        DevolutionPolicy.shouldRestoreStock(
          _saleItem('p1', productType: ProductType.nonInventory),
        ),
        isFalse,
      );
    });
  });
}
