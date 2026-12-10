import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/foundation.dart';

/// ViewController local para la pantalla de Facturación.
///
/// Concentra filtros de listado, el estado del carrito para crear una nueva
/// factura, cálculos delegados a [InvoiceTotalsPolicy] y el mapeo a
/// [CreateInvoice].
class InvoicesViewController extends ChangeNotifier {
  String? _statusFilter;
  String _searchQuery = '';

  ClientInDb? _selectedClient;
  final List<SaleItem> _saleItems = [];
  String _paymentType = PaymentType.cash;
  String _paymentMethod = PaymentMethod.cash;
  String _bankReference = '';
  String _description = '';
  double _taxRate = 0;
  String? _discountType;
  int _discountValue = 0;

  String? get statusFilter => _statusFilter;
  String get searchQuery => _searchQuery;

  ClientInDb? get selectedClient => _selectedClient;
  List<SaleItem> get saleItems => List.unmodifiable(_saleItems);
  String get paymentType => _paymentType;
  String get paymentMethod => _paymentMethod;
  String get bankReference => _bankReference;
  String get description => _description;
  double get taxRate => _taxRate;
  String? get discountType => _discountType;
  int get discountValue => _discountValue;

  List<SaleItem> get normalizedItems =>
      InvoiceTotalsPolicy.normalizeSaleItems(_saleItems, _taxRate);

  InvoiceTotalsBreakdown get totalsBreakdown =>
      InvoiceTotalsPolicy.calculateInvoiceTotals(
        normalizedItems,
        _discountType,
        _discountValue,
      );

  int get totalItems => _saleItems.fold(0, (sum, item) => sum + item.quantity);
  int get subTotal => totalsBreakdown.subTotal;
  int get itemDiscounts => totalsBreakdown.itemDiscounts;
  int get invoiceDiscount => totalsBreakdown.invoiceDiscount;
  int get totalIva => totalsBreakdown.totalIva;
  int get totalCost => totalsBreakdown.totalCost;
  int get total => totalsBreakdown.total;

  bool get canSubmit => _selectedClient != null && _saleItems.isNotEmpty;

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

  void setSelectedClient(ClientInDb? client) {
    _selectedClient = client;
    notifyListeners();
  }

  void setPaymentType(String value) {
    if (_paymentType == value) return;
    _paymentType = value;
    if (PaymentMethod.values.contains(value)) {
      _paymentMethod = value;
    }
    notifyListeners();
  }

  void setPaymentMethod(String value) {
    if (_paymentMethod == value) return;
    _paymentMethod = value;
    notifyListeners();
  }

  void setBankReference(String value) {
    _bankReference = value.trim();
    notifyListeners();
  }

  void setDescription(String value) {
    _description = value;
    notifyListeners();
  }

  void setTaxRate(double value) {
    _taxRate = value < 0 ? 0 : value;
    notifyListeners();
  }

  void setDiscount({String? type, int value = 0}) {
    _discountType = type;
    _discountValue = value < 0 ? 0 : value;
    notifyListeners();
  }

  void addProduct(
    ProductInDb product, {
    int quantity = 1,
    int selectedPrice = 1,
  }) {
    if (quantity <= 0) return;

    final price = switch (selectedPrice) {
      2 => product.account.price2 > 0 ? product.account.price2 : product.account.price1,
      3 => product.account.price3 > 0 ? product.account.price3 : product.account.price1,
      _ => product.account.price1,
    };

    final existingIndex = _saleItems.indexWhere(
      (item) =>
          item.product.id == product.id &&
          item.selectedPrice == selectedPrice,
    );

    if (existingIndex >= 0) {
      final current = _saleItems[existingIndex];
      final updatedQty = current.quantity + quantity;
      _saleItems[existingIndex] = _buildSaleItem(
        productItem: current.product,
        selectedPrice: selectedPrice,
        quantity: updatedQty,
        cost: current.cost,
        price: current.price,
        index: existingIndex,
      );
    } else {
      final productItem = ProductItem(
        id: product.id,
        name: product.name,
        code: product.code,
        unitName: product.unitName,
        brandName: product.brandName,
        categoryName: product.categoryName,
        tags: product.tags,
        productType: product.productType,
        mainImage: product.mainImage,
        hasIva: product.hasIva,
      );
      _saleItems.add(
        _buildSaleItem(
          productItem: productItem,
          selectedPrice: selectedPrice,
          quantity: quantity,
          cost: product.account.cost,
          price: price,
          index: _saleItems.length,
        ),
      );
    }
    notifyListeners();
  }

  void updateItemQuantity(int index, int quantity) {
    if (index < 0 || index >= _saleItems.length) return;
    if (quantity <= 0) {
      removeItemAt(index);
      return;
    }
    final current = _saleItems[index];
    _saleItems[index] = _buildSaleItem(
      productItem: current.product,
      selectedPrice: current.selectedPrice,
      quantity: quantity,
      cost: current.cost,
      price: current.price,
      index: index,
    );
    notifyListeners();
  }

  void removeItemAt(int index) {
    if (index < 0 || index >= _saleItems.length) return;
    _saleItems.removeAt(index);
    notifyListeners();
  }

  void clearCart() {
    _selectedClient = null;
    _saleItems.clear();
    _paymentType = PaymentType.cash;
    _paymentMethod = PaymentMethod.cash;
    _bankReference = '';
    _description = '';
    _discountType = null;
    _discountValue = 0;
    notifyListeners();
  }

  CreateInvoice? toCreateInvoice({
    String status = InvoiceStatus.draft,
    String branchId = 'ORIGIN_BRANCH',
  }) {
    final client = _selectedClient;
    if (client == null || _saleItems.isEmpty) return null;

    final items = normalizedItems;
    final requiresBankRef =
        _paymentType == PaymentType.transfer ||
        _paymentType == PaymentType.card;

    return CreateInvoice(
      clientId: client.id,
      branchId: branchId,
      saleItems: items,
      description: _description.trim(),
      status: status,
      paymentType: _paymentType,
      bankReference: requiresBankRef ? _bankReference : '',
      paymentDetail: _paymentType == PaymentType.cash
          ? PaymentDetail(tenderedAmount: total)
          : null,
      discountType: _discountType,
      discountValue: _discountValue,
    );
  }

  List<InvoiceInDb> filterInvoices(List<InvoiceInDb> invoices) {
    final query = _searchQuery.toLowerCase();
    return invoices.where((invoice) {
      if (_statusFilter != null && invoice.status != _statusFilter) {
        return false;
      }
      if (query.isEmpty) return true;
      return invoice.docNumber.toLowerCase().contains(query) ||
          invoice.clientInfo.fullName.toLowerCase().contains(query) ||
          invoice.description.toLowerCase().contains(query);
    }).toList();
  }

  List<InvoiceCancellationRequestInDb> filterCancellationRequests(
    List<InvoiceCancellationRequestInDb> requests,
  ) {
    final query = _searchQuery.toLowerCase();
    if (query.isEmpty) return requests;
    return requests.where((req) {
      return req.docNumber.toLowerCase().contains(query) ||
          req.invoiceDocNumber.toLowerCase().contains(query) ||
          req.clientInfo.fullName.toLowerCase().contains(query) ||
          req.reason.toLowerCase().contains(query);
    }).toList();
  }

  SaleItem _buildSaleItem({
    required ProductItem productItem,
    required int selectedPrice,
    required int quantity,
    required int cost,
    required int price,
    required int index,
  }) {
    final raw = SaleItem(
      product: productItem,
      selectedPrice: selectedPrice,
      quantity: quantity,
      cost: cost,
      price: price,
      invoiceItemIndex: index,
    );
    return InvoiceTotalsPolicy.normalizeSaleItems([raw], _taxRate).first;
  }
}
