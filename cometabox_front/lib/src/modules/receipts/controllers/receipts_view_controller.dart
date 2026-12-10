import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Estado local de la pantalla y diálogo de Recibos (patrón OKF ViewController).
class ReceiptsViewController extends ChangeNotifier {
  final TextEditingController searchController = TextEditingController();
  final TextEditingController amountController = TextEditingController();
  final TextEditingController bankReferenceController = TextEditingController();
  final TextEditingController notesController = TextEditingController();

  String _searchQuery = '';
  String? _paymentMethodFilter;
  String? _requestStatusFilter;
  InvoiceInDb? _selectedInvoice;
  String _paymentMethod = PaymentMethod.cash;

  String get searchQuery => _searchQuery;
  String? get paymentMethodFilter => _paymentMethodFilter;
  String? get requestStatusFilter => _requestStatusFilter;
  InvoiceInDb? get selectedInvoice => _selectedInvoice;
  String get paymentMethod => _paymentMethod;

  bool get requiresBankReference =>
      _paymentMethod == PaymentMethod.card ||
      _paymentMethod == PaymentMethod.transfer;

  /// Monto a abonar en centavos parseado desde [amountController].
  int get amountInCents {
    final normalized = amountController.text.trim().replaceAll(',', '.');
    final value = double.tryParse(normalized);
    if (value == null || value <= 0) return 0;
    return (value * 100).round();
  }

  bool get canSubmitReceipt {
    final invoice = _selectedInvoice;
    if (invoice == null) return false;
    final cents = amountInCents;
    if (cents <= 0 || cents > invoice.totalRemaining) return false;
    if (requiresBankReference && bankReferenceController.text.trim().isEmpty) {
      return false;
    }
    return true;
  }

  void setSearchQuery(String value) {
    final normalized = value.trim();
    if (_searchQuery == normalized) return;
    _searchQuery = normalized;
    notifyListeners();
  }

  void setPaymentMethodFilter(String? method) {
    if (_paymentMethodFilter == method) return;
    _paymentMethodFilter = method;
    notifyListeners();
  }

  void setRequestStatusFilter(String? status) {
    if (_requestStatusFilter == status) return;
    _requestStatusFilter = status;
    notifyListeners();
  }

  void selectInvoice(InvoiceInDb? invoice) {
    _selectedInvoice = invoice;
    if (invoice != null) {
      amountController.text = (invoice.totalRemaining / 100).toStringAsFixed(2);
    } else {
      amountController.clear();
    }
    notifyListeners();
  }

  void setPaymentMethod(String method) {
    if (_paymentMethod == method) return;
    _paymentMethod = method;
    if (!requiresBankReference) {
      bankReferenceController.clear();
    }
    notifyListeners();
  }

  void notifyFormChanged() {
    notifyListeners();
  }

  void resetCreateForm() {
    _selectedInvoice = null;
    _paymentMethod = PaymentMethod.cash;
    amountController.clear();
    bankReferenceController.clear();
    notesController.clear();
    notifyListeners();
  }

  /// Filtra facturas completadas a crédito con saldo pendiente.
  List<InvoiceInDb> filterPendingCreditInvoices(List<InvoiceInDb> invoices) {
    return invoices
        .where(
          (inv) =>
              !inv.isDeleted &&
              inv.status == InvoiceStatus.completed &&
              inv.paymentType == PaymentType.credit &&
              inv.financialStatus != FinancialStatus.paid &&
              inv.totalRemaining > 0,
        )
        .toList();
  }

  /// Filtra la lista de recibos por búsqueda local y método de pago.
  List<ReceiptInDb> filterReceipts(List<ReceiptInDb> receipts) {
    final query = _searchQuery.toLowerCase();
    return receipts.where((receipt) {
      if (_paymentMethodFilter != null &&
          receipt.paymentMethod != _paymentMethodFilter) {
        return false;
      }
      if (query.isEmpty) return true;
      final docMatch = receipt.docNumber.toLowerCase().contains(query);
      final clientMatch = receipt.clientInfo.fullName.toLowerCase().contains(
        query,
      );
      final invoiceMatch = receipt.appliedInvoices.any(
        (inv) => inv.docNumber.toLowerCase().contains(query),
      );
      final refMatch = receipt.bankReference.toLowerCase().contains(query);
      return docMatch || clientMatch || invoiceMatch || refMatch;
    }).toList();
  }

  /// Filtra solicitudes de anulación por búsqueda local y estado.
  List<ReceiptCancellationRequestInDb> filterRequests(
    List<ReceiptCancellationRequestInDb> requests,
  ) {
    final query = _searchQuery.toLowerCase();
    return requests.where((req) {
      if (_requestStatusFilter != null && req.status != _requestStatusFilter) {
        return false;
      }
      if (query.isEmpty) return true;
      return req.docNumber.toLowerCase().contains(query) ||
          req.receiptDocNumber.toLowerCase().contains(query) ||
          req.clientInfo.fullName.toLowerCase().contains(query) ||
          req.reason.toLowerCase().contains(query);
    }).toList();
  }

  /// Construye el DTO [CreateReceipt] a partir del estado actual del formulario.
  CreateReceipt? toCreateReceipt({String? branchId}) {
    final invoice = _selectedInvoice;
    final totalCents = amountInCents;
    if (invoice == null || totalCents <= 0) return null;

    return CreateReceipt(
      clientId: invoice.clientId,
      branchId: branchId ?? invoice.branchId,
      appliedInvoices: [
        AppliedInvoice(
          invoiceId: invoice.id,
          docNumber: invoice.docNumber,
          amountApplied: totalCents,
        ),
      ],
      paymentMethod: _paymentMethod,
      bankReference: bankReferenceController.text.trim(),
      total: totalCents,
    );
  }

  @override
  void dispose() {
    searchController.dispose();
    amountController.dispose();
    bankReferenceController.dispose();
    notesController.dispose();
    super.dispose();
  }
}
