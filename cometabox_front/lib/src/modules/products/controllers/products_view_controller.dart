import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Estado local y mapeo de formularios/filtros para el módulo de Productos e
/// Inventario (patrón OKF `ViewController`).
class ProductsViewController extends ChangeNotifier {
  // --- Búsqueda y filtros del catálogo ---
  final TextEditingController searchController = TextEditingController();
  String _searchQuery = '';
  ProductType? _selectedType;
  bool? _isActiveFilter;

  String get searchQuery => _searchQuery;
  ProductType? get selectedType => _selectedType;
  bool? get isActiveFilter => _isActiveFilter;

  void setSearchQuery(String value) {
    final normalized = value.trim();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  void setSelectedType(ProductType? type) {
    if (_selectedType == type) return;
    _selectedType = type;
    notifyListeners();
  }

  void setIsActiveFilter(bool? isActive) {
    if (_isActiveFilter == isActive) return;
    _isActiveFilter = isActive;
    notifyListeners();
  }

  void clearFilters() {
    searchController.clear();
    _searchQuery = '';
    _selectedType = null;
    _isActiveFilter = null;
    notifyListeners();
  }

  ProductQueryParams toQueryParams() {
    return ProductQueryParams(
      productType: _selectedType?.apiValue,
      isActive: _isActiveFilter,
    );
  }

  // --- Formulario de creación / edición de producto ---
  final TextEditingController nameController = TextEditingController();
  final TextEditingController skuController = TextEditingController();
  final TextEditingController descriptionController = TextEditingController();
  final TextEditingController costController = TextEditingController(
    text: '0.00',
  );
  final TextEditingController price1Controller = TextEditingController(
    text: '0.00',
  );
  final TextEditingController price2Controller = TextEditingController(
    text: '0.00',
  );
  final TextEditingController price3Controller = TextEditingController(
    text: '0.00',
  );
  final TextEditingController quantityController = TextEditingController(
    text: '0',
  );

  ProductType _productType = ProductType.item;
  bool _isActive = true;

  ProductType get productType => _productType;
  bool get isActive => _isActive;
  bool get tracksInventory => _productType.tracksInventory;

  void setProductType(ProductType type) {
    if (_productType == type) return;
    _productType = type;
    if (!type.tracksInventory) {
      quantityController.text = '0';
    }
    notifyListeners();
  }

  void setIsActive(bool value) {
    if (_isActive == value) return;
    _isActive = value;
    notifyListeners();
  }

  void loadProduct(ProductInDb? product) {
    if (product == null) {
      nameController.clear();
      skuController.clear();
      descriptionController.clear();
      costController.text = '0.00';
      price1Controller.text = '0.00';
      price2Controller.text = '0.00';
      price3Controller.text = '0.00';
      quantityController.text = '0';
      _productType = ProductType.item;
      _isActive = true;
    } else {
      nameController.text = product.name;
      skuController.text = product.code;
      descriptionController.text = product.description ?? '';
      _productType = product.productType;
      _isActive = product.isActive;
      costController.text = formatCentsToInput(product.account.cost);
      price1Controller.text = formatCentsToInput(product.account.price1);
      price2Controller.text = formatCentsToInput(product.account.price2);
      price3Controller.text = formatCentsToInput(product.account.price3);
      quantityController.text = product.tracksInventory
          ? product.account.quantity.toString()
          : '0';
    }
    notifyListeners();
  }

  CreateProduct toCreateProduct() {
    final description = descriptionController.text.trim();
    return CreateProduct(
      name: nameController.text.trim(),
      code: skuController.text.trim(),
      description: description.isEmpty ? null : description,
      productType: _productType,
      isActive: _isActive,
      account: ProductAccount(
        cost: parseCents(costController.text),
        quantity: tracksInventory ? parseQuantity(quantityController.text) : 0,
        price1: parseCents(price1Controller.text),
        price2: parseCents(price2Controller.text),
        price3: parseCents(price3Controller.text),
      ),
    );
  }

  UpdateProduct toUpdateProduct() {
    final description = descriptionController.text.trim();
    return UpdateProduct(
      name: nameController.text.trim(),
      code: skuController.text.trim(),
      description: description.isEmpty ? null : description,
      productType: _productType,
      isActive: _isActive,
      account: UpdateProductAccount(
        cost: parseCents(costController.text),
        quantity: tracksInventory ? parseQuantity(quantityController.text) : 0,
        price1: parseCents(price1Controller.text),
        price2: parseCents(price2Controller.text),
        price3: parseCents(price3Controller.text),
      ),
    );
  }

  // --- Controlador de ajuste manual de stock ---
  final TextEditingController stockDeltaController = TextEditingController();
  bool _isStockAddition = true;

  bool get isStockAddition => _isStockAddition;

  void setIsStockAddition(bool value) {
    if (_isStockAddition == value) return;
    _isStockAddition = value;
    notifyListeners();
  }

  void resetStockAdjustment() {
    stockDeltaController.clear();
    _isStockAddition = true;
    notifyListeners();
  }

  int get parsedStockQuantity =>
      int.tryParse(stockDeltaController.text.trim()) ?? 0;

  int get stockDelta =>
      _isStockAddition ? parsedStockQuantity : -parsedStockQuantity;

  PolicyDecision validateStockAdjustment(ProductInDb product) {
    final policy = ProductPolicy(
      productType: product.productType,
      quantity: product.account.quantity,
    );
    return policy.validateStockAdjustment(stockDelta);
  }

  // --- Utilidades de conversión ---
  static int parseCents(String raw) {
    final normalized = raw.trim().replaceAll(',', '.');
    if (normalized.isEmpty) return 0;
    final value = double.tryParse(normalized) ?? 0;
    if (value <= 0) return 0;
    return (value * 100).round();
  }

  static String formatCentsToInput(int cents) {
    return (cents / 100).toStringAsFixed(2);
  }

  static int parseQuantity(String raw) {
    final value = int.tryParse(raw.trim()) ?? 0;
    return value < 0 ? 0 : value;
  }

  @override
  void dispose() {
    searchController.dispose();
    nameController.dispose();
    skuController.dispose();
    descriptionController.dispose();
    costController.dispose();
    price1Controller.dispose();
    price2Controller.dispose();
    price3Controller.dispose();
    quantityController.dispose();
    stockDeltaController.dispose();
    super.dispose();
  }
}
