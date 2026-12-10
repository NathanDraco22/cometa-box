import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// ViewController local para la pantalla de Devoluciones.
///
/// Gestiona filtros de listado, selección de factura origen, cantidades por
/// ítem a devolver, validación vía [DevolutionPolicy] y mapeo a
/// [CreateDevolution].
class DevolutionsViewController extends ChangeNotifier {
  String? _statusFilter;
  String _searchQuery = '';

  InvoiceInDb? _selectedInvoice;
  final Map<int, int> _returnedQuantitiesByIndex = {};
  String _description = '';

  String? get statusFilter => _statusFilter;
  String get searchQuery => _searchQuery;
  InvoiceInDb? get selectedInvoice => _selectedInvoice;
  String get description => _description;

  void setStatusFilter(String? status) {
    if (_statusFilter == status) return;
    _statusFilter = status;
    notifyListeners();
  }

  void setSearchQuery(String query) {
    final trimmed = query.trim();
    if (_searchQuery == trimmed) return;
    _searchQuery = trimmed;
    notifyListeners();
  }

  void selectInvoice(InvoiceInDb? invoice) {
    _selectedInvoice = invoice;
    _returnedQuantitiesByIndex.clear();
    notifyListeners();
  }

  void setDescription(String value) {
    _description = value;
    notifyListeners();
  }

  int quantityForIndex(int index) => _returnedQuantitiesByIndex[index] ?? 0;

  void setReturnQuantity(int index, int quantity) {
    final invoice = _selectedInvoice;
    if (invoice == null || index < 0 || index >= invoice.saleItems.length) {
      return;
    }
    final maxQty = invoice.saleItems[index].quantity;
    final clamped = quantity.clamp(0, maxQty);
    if (clamped <= 0) {
      _returnedQuantitiesByIndex.remove(index);
    } else {
      _returnedQuantitiesByIndex[index] = clamped;
    }
    notifyListeners();
  }

  List<SaleItem> get returnedItems {
    final invoice = _selectedInvoice;
    if (invoice == null) return const [];

    final items = <SaleItem>[];
    for (var i = 0; i < invoice.saleItems.length; i++) {
      final qty = _returnedQuantitiesByIndex[i] ?? 0;
      if (qty <= 0) continue;
      final source = invoice.saleItems[i];
      final subTotal = qty * source.price;
      final proportionalIva = source.quantity > 0
          ? ((source.iva * qty) / source.quantity).round()
          : 0;
      final proportionalDiscount = source.quantity > 0
          ? ((source.totalDiscount * qty) / source.quantity).round()
          : 0;

      items.add(
        SaleItem(
          product: source.product,
          selectedPrice: source.selectedPrice,
          quantity: qty,
          cost: source.cost,
          price: source.price,
          subTotal: subTotal,
          discountType: source.discountType,
          discountValue: source.discountValue,
          totalDiscount: proportionalDiscount,
          iva: proportionalIva,
          total: subTotal - proportionalDiscount + proportionalIva,
          invoiceItemIndex: i,
        ),
      );
    }
    return items;
  }

  int get totalReturnedUnits =>
      returnedItems.fold(0, (sum, item) => sum + item.quantity);

  int get totalAmount => returnedItems.fold(0, (sum, item) => sum + item.total);

  PolicyDecision validateSelection() {
    final invoice = _selectedInvoice;
    if (invoice == null) {
      return const PolicyDecision.deny(
        code: 'INVOICE_REQUIRED',
        reason: 'Selecciona una factura completada.',
      );
    }
    return DevolutionPolicy.validateItems(
      invoice: invoice,
      returnedItems: returnedItems,
    );
  }

  bool get canSubmit => validateSelection().allowed;

  CreateDevolution? toCreateDevolution({
    String status = DevolutionStatus.pending,
    String branchId = 'ORIGIN_BRANCH',
  }) {
    final invoice = _selectedInvoice;
    if (invoice == null) return null;
    final items = returnedItems;
    final decision = DevolutionPolicy.validateItems(
      invoice: invoice,
      returnedItems: items,
    );
    if (!decision.allowed) return null;

    return CreateDevolution(
      clientId: invoice.clientId,
      originalInvoiceId: invoice.id,
      branchId: branchId,
      returnedItems: items,
      description: _description.trim(),
      status: status,
    );
  }

  List<DevolutionInDb> filterDevolutions(List<DevolutionInDb> devolutions) {
    final query = _searchQuery.toLowerCase();
    return devolutions.where((devolution) {
      if (_statusFilter != null && devolution.status != _statusFilter) {
        return false;
      }
      if (query.isEmpty) return true;
      return devolution.docNumber.toLowerCase().contains(query) ||
          devolution.originalInvoiceDocNumber.toLowerCase().contains(query) ||
          devolution.clientInfo.fullName.toLowerCase().contains(query) ||
          devolution.description.toLowerCase().contains(query);
    }).toList();
  }
}
