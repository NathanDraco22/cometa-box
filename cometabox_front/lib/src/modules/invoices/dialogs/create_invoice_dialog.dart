import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../controllers/invoices_view_controller.dart';

/// Abre el diálogo para crear una factura (borrador o completada).
Future<CreateInvoice?> showCreateInvoiceDialog(BuildContext context) async {
  final readClientCubit = context.read<ReadClientCubit>();
  final readProductCubit = context.read<ReadProductCubit>();

  return showDialog<CreateInvoice?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) => MultiBlocProvider(
      providers: [
        BlocProvider.value(value: readClientCubit),
        BlocProvider.value(value: readProductCubit),
      ],
      child: const _CreateInvoiceDialog(),
    ),
  );
}

class _CreateInvoiceDialog extends StatefulWidget {
  const _CreateInvoiceDialog();

  @override
  State<_CreateInvoiceDialog> createState() => _CreateInvoiceDialogState();
}

class _CreateInvoiceDialogState extends State<_CreateInvoiceDialog> {
  late final InvoicesViewController _controller;
  late final TextEditingController _descriptionController;
  late final TextEditingController _bankReferenceController;
  String _productQuery = '';
  int _selectedPriceLevel = 1;

  static final NumberFormat _currencyFormat = NumberFormat.currency(
    symbol: r'$',
    decimalDigits: 2,
  );

  @override
  void initState() {
    super.initState();
    _controller = InvoicesViewController();
    _descriptionController = TextEditingController();
    _bankReferenceController = TextEditingController();
  }

  @override
  void dispose() {
    _descriptionController.dispose();
    _bankReferenceController.dispose();
    _controller.dispose();
    super.dispose();
  }

  String _formatCents(int cents) => _currencyFormat.format(cents / 100.0);

  String _paymentTypeLabel(String type) {
    return switch (type) {
      PaymentType.cash => 'Efectivo',
      PaymentType.credit => 'Crédito',
      PaymentType.transfer => 'Transferencia',
      PaymentType.card => 'Tarjeta',
      PaymentType.check => 'Cheque',
      PaymentType.mixed => 'Mixto',
      _ => 'Otro',
    };
  }

  void _submit(String status) {
    _controller.setDescription(_descriptionController.text);
    _controller.setBankReference(_bankReferenceController.text);
    final dto = _controller.toCreateInvoice(status: status);
    if (dto == null) return;
    Navigator.of(context).pop(dto);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Dialog(
      insetPadding: const EdgeInsets.all(24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 920, maxHeight: 720),
        child: ListenableBuilder(
          listenable: _controller,
          builder: (context, _) {
            final needsBankRef =
                _controller.paymentType == PaymentType.transfer ||
                _controller.paymentType == PaymentType.card;

            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(24, 20, 16, 12),
                  child: Row(
                    children: [
                      const Icon(Icons.receipt_long_outlined),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Nueva factura',
                          style: theme.textTheme.titleLarge?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      IconButton(
                        onPressed: () => Navigator.of(context).pop(null),
                        icon: const Icon(Icons.close),
                      ),
                    ],
                  ),
                ),
                const Divider(height: 1),
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              flex: 3,
                              child: _ClientSelector(
                                selectedClient: _controller.selectedClient,
                                onChanged: _controller.setSelectedClient,
                              ),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              flex: 2,
                              child: DropdownButtonFormField<String>(
                                initialValue: _controller.paymentType,
                                decoration: const InputDecoration(
                                  labelText: 'Tipo de pago',
                                ),
                                items: PaymentType.values
                                    .where((t) => t != PaymentType.mixed)
                                    .map(
                                      (type) => DropdownMenuItem(
                                        value: type,
                                        child: Text(_paymentTypeLabel(type)),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (value) {
                                  if (value != null) {
                                    _controller.setPaymentType(value);
                                  }
                                },
                              ),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              flex: 2,
                              child: DropdownButtonFormField<int>(
                                initialValue: _selectedPriceLevel,
                                decoration: const InputDecoration(
                                  labelText: 'Lista de precio',
                                ),
                                items: const [
                                  DropdownMenuItem(
                                    value: 1,
                                    child: Text('Precio 1'),
                                  ),
                                  DropdownMenuItem(
                                    value: 2,
                                    child: Text('Precio 2'),
                                  ),
                                  DropdownMenuItem(
                                    value: 3,
                                    child: Text('Precio 3'),
                                  ),
                                ],
                                onChanged: (value) {
                                  if (value != null) {
                                    setState(() => _selectedPriceLevel = value);
                                  }
                                },
                              ),
                            ),
                          ],
                        ),
                        if (needsBankRef) ...[
                          const SizedBox(height: 12),
                          TextField(
                            controller: _bankReferenceController,
                            decoration: const InputDecoration(
                              labelText: 'Referencia bancaria',
                              hintText: 'Número de comprobante o autorización',
                            ),
                          ),
                        ],
                        const SizedBox(height: 16),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              flex: 5,
                              child: _ProductPickerPanel(
                                query: _productQuery,
                                selectedPriceLevel: _selectedPriceLevel,
                                onQueryChanged: (q) =>
                                    setState(() => _productQuery = q),
                                onAddProduct: (product) {
                                  _controller.addProduct(
                                    product,
                                    selectedPrice: _selectedPriceLevel,
                                  );
                                },
                                formatCents: _formatCents,
                              ),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              flex: 6,
                              child: _CartPanel(
                                controller: _controller,
                                formatCents: _formatCents,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        TextField(
                          controller: _descriptionController,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText: 'Descripción / Notas',
                            hintText: 'Observaciones opcionales de la factura',
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const Divider(height: 1),
                Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 24,
                    vertical: 16,
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: Wrap(
                          spacing: 20,
                          runSpacing: 6,
                          children: [
                            Text(
                              'Ítems: ${_controller.totalItems}',
                              style: theme.textTheme.bodyMedium,
                            ),
                            Text(
                              'Subtotal: ${_formatCents(_controller.subTotal)}',
                              style: theme.textTheme.bodyMedium,
                            ),
                            if (_controller.totalIva > 0)
                              Text(
                                'IVA: ${_formatCents(_controller.totalIva)}',
                                style: theme.textTheme.bodyMedium,
                              ),
                            Text(
                              'Total: ${_formatCents(_controller.total)}',
                              style: theme.textTheme.titleMedium?.copyWith(
                                fontWeight: FontWeight.w700,
                                color: theme.colorScheme.primary,
                              ),
                            ),
                          ],
                        ),
                      ),
                      TextButton(
                        onPressed: () => Navigator.of(context).pop(null),
                        child: const Text('Cancelar'),
                      ),
                      const SizedBox(width: 8),
                      OutlinedButton(
                        onPressed: _controller.canSubmit
                            ? () => _submit(InvoiceStatus.draft)
                            : null,
                        child: const Text('Guardar borrador'),
                      ),
                      const SizedBox(width: 8),
                      FilledButton.icon(
                        onPressed: _controller.canSubmit
                            ? () => _submit(InvoiceStatus.completed)
                            : null,
                        icon: const Icon(Icons.check_circle_outline, size: 18),
                        label: const Text('Completar factura'),
                      ),
                    ],
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _ClientSelector extends StatelessWidget {
  const _ClientSelector({
    required this.selectedClient,
    required this.onChanged,
  });

  final ClientInDb? selectedClient;
  final ValueChanged<ClientInDb?> onChanged;

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ReadClientCubit, ReadClientState>(
      builder: (context, state) {
        final clients = switch (state) {
          ReadClientSuccess(:final items) => items,
          _ => const <ClientInDb>[],
        };

        return DropdownButtonFormField<String>(
          initialValue: selectedClient?.id,
          isExpanded: true,
          decoration: InputDecoration(
            labelText: 'Cliente *',
            hintText: state is ReadClientLoading
                ? 'Cargando clientes...'
                : 'Seleccione un cliente',
          ),
          items: clients
              .map(
                (client) => DropdownMenuItem<String>(
                  value: client.id,
                  child: Text(
                    client.phone.isNotEmpty
                        ? '${client.fullName} (${client.phone})'
                        : client.fullName,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              )
              .toList(),
          onChanged: (id) {
            final match = clients.where((c) => c.id == id).firstOrNull;
            onChanged(match);
          },
        );
      },
    );
  }
}

class _ProductPickerPanel extends StatelessWidget {
  const _ProductPickerPanel({
    required this.query,
    required this.selectedPriceLevel,
    required this.onQueryChanged,
    required this.onAddProduct,
    required this.formatCents,
  });

  final String query;
  final int selectedPriceLevel;
  final ValueChanged<String> onQueryChanged;
  final ValueChanged<ProductInDb> onAddProduct;
  final String Function(int) formatCents;

  int _resolvePrice(ProductInDb product) {
    return switch (selectedPriceLevel) {
      2 => product.account.price2 > 0
          ? product.account.price2
          : product.account.price1,
      3 => product.account.price3 > 0
          ? product.account.price3
          : product.account.price1,
      _ => product.account.price1,
    };
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Productos y servicios',
              style: theme.textTheme.titleSmall?.copyWith(
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 10),
            SearchFieldDebounced(
              hintText: 'Buscar producto por nombre o código...',
              onChanged: onQueryChanged,
            ),
            const SizedBox(height: 10),
            SizedBox(
              height: 260,
              child: BlocBuilder<ReadProductCubit, ReadProductState>(
                builder: (context, state) {
                  if (state is ReadProductLoading) {
                    return const Center(child: CircularProgressIndicator());
                  }
                  if (state is ReadProductError) {
                    return Center(child: Text(state.message));
                  }
                  final products = switch (state) {
                    ReadProductSuccess(:final items) => items.where((p) {
                        if (!p.isActive) return false;
                        if (query.isEmpty) return true;
                        final q = query.toLowerCase();
                        return p.name.toLowerCase().contains(q) ||
                            p.code.toLowerCase().contains(q);
                      }).toList(),
                    _ => const <ProductInDb>[],
                  };

                  if (products.isEmpty) {
                    return const EmptyState(
                      icon: Icons.inventory_2_outlined,
                      title: 'Sin productos',
                      subtitle: 'No se encontraron productos disponibles.',
                    );
                  }

                  return ListView.separated(
                    itemCount: products.length,
                    separatorBuilder: (_, _) => const Divider(height: 1),
                    itemBuilder: (context, index) {
                      final product = products[index];
                      final price = _resolvePrice(product);
                      return ListTile(
                        dense: true,
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 6,
                        ),
                        title: Text(
                          product.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                        subtitle: Text(
                          product.tracksInventory
                              ? '${product.displayCode} · Stock: ${product.account.quantity}'
                              : '${product.displayCode} · Servicio',
                          style: theme.textTheme.bodySmall,
                        ),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(
                              formatCents(price),
                              style: theme.textTheme.bodyMedium?.copyWith(
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            const SizedBox(width: 6),
                            IconButton(
                              tooltip: 'Agregar',
                              onPressed: () => onAddProduct(product),
                              icon: const Icon(Icons.add_circle_outline),
                            ),
                          ],
                        ),
                      );
                    },
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _CartPanel extends StatelessWidget {
  const _CartPanel({
    required this.controller,
    required this.formatCents,
  });

  final InvoicesViewController controller;
  final String Function(int) formatCents;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final items = controller.normalizedItems;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Detalle de factura (${items.length})',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                if (items.isNotEmpty)
                  TextButton(
                    onPressed: controller.clearCart,
                    child: const Text('Limpiar'),
                  ),
              ],
            ),
            const SizedBox(height: 10),
            SizedBox(
              height: 312,
              child: items.isEmpty
                  ? const EmptyState(
                      icon: Icons.shopping_cart_outlined,
                      title: 'Carrito vacío',
                      subtitle: 'Agrega productos desde el panel izquierdo.',
                    )
                  : ListView.separated(
                      itemCount: items.length,
                      separatorBuilder: (_, _) => const Divider(height: 1),
                      itemBuilder: (context, index) {
                        final item = items[index];
                        return Padding(
                          padding: const EdgeInsets.symmetric(vertical: 6),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      item.product.name,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: theme.textTheme.bodyMedium
                                          ?.copyWith(
                                            fontWeight: FontWeight.w600,
                                          ),
                                    ),
                                    Text(
                                      '${formatCents(item.price)} c/u',
                                      style: theme.textTheme.bodySmall,
                                    ),
                                  ],
                                ),
                              ),
                              IconButton(
                                icon: const Icon(
                                  Icons.remove_circle_outline,
                                  size: 20,
                                ),
                                onPressed: () => controller.updateItemQuantity(
                                  index,
                                  item.quantity - 1,
                                ),
                              ),
                              Text(
                                '${item.quantity}',
                                style: theme.textTheme.bodyMedium?.copyWith(
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              IconButton(
                                icon: const Icon(
                                  Icons.add_circle_outline,
                                  size: 20,
                                ),
                                onPressed: () => controller.updateItemQuantity(
                                  index,
                                  item.quantity + 1,
                                ),
                              ),
                              SizedBox(
                                width: 76,
                                child: Text(
                                  formatCents(item.total),
                                  textAlign: TextAlign.end,
                                  style: theme.textTheme.bodyMedium?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                              IconButton(
                                icon: const Icon(
                                  Icons.delete_outline,
                                  size: 18,
                                ),
                                onPressed: () => controller.removeItemAt(index),
                              ),
                            ],
                          ),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
