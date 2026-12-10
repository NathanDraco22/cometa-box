import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../widgets/common/empty_state.dart';
import '../controllers/devolutions_view_controller.dart';

/// Abre el diálogo para crear una devolución a partir de una factura completada.
Future<CreateDevolution?> showCreateDevolutionDialog(
  BuildContext context,
) async {
  final readInvoiceCubit = context.read<ReadInvoiceCubit>();

  return showDialog<CreateDevolution?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) => BlocProvider.value(
      value: readInvoiceCubit,
      child: const _CreateDevolutionDialog(),
    ),
  );
}

class _CreateDevolutionDialog extends StatefulWidget {
  const _CreateDevolutionDialog();

  @override
  State<_CreateDevolutionDialog> createState() =>
      _CreateDevolutionDialogState();
}

class _CreateDevolutionDialogState extends State<_CreateDevolutionDialog> {
  late final DevolutionsViewController _controller;
  late final TextEditingController _descriptionController;

  static final NumberFormat _currencyFormat = NumberFormat.currency(
    symbol: r'$',
    decimalDigits: 2,
  );

  @override
  void initState() {
    super.initState();
    _controller = DevolutionsViewController();
    _descriptionController = TextEditingController();
  }

  @override
  void dispose() {
    _descriptionController.dispose();
    _controller.dispose();
    super.dispose();
  }

  String _formatCents(int cents) => _currencyFormat.format(cents / 100.0);

  void _submit(String status) {
    _controller.setDescription(_descriptionController.text);
    final dto = _controller.toCreateDevolution(status: status);
    if (dto == null) return;
    Navigator.of(context).pop(dto);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Dialog(
      insetPadding: const EdgeInsets.all(24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 760, maxHeight: 680),
        child: ListenableBuilder(
          listenable: _controller,
          builder: (context, _) {
            final selectedInvoice = _controller.selectedInvoice;
            final validation = _controller.validateSelection();

            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(24, 20, 16, 12),
                  child: Row(
                    children: [
                      const Icon(Icons.assignment_return_outlined),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Nueva devolución',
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
                        BlocBuilder<ReadInvoiceCubit, ReadInvoiceState>(
                          builder: (context, state) {
                            final invoices = switch (state) {
                              ReadInvoiceSuccess(:final items) =>
                                items
                                    .where(
                                      (i) => i.status == InvoiceStatus.completed,
                                    )
                                    .toList(),
                              _ => const <InvoiceInDb>[],
                            };

                            return DropdownButtonFormField<String>(
                              initialValue: selectedInvoice?.id,
                              isExpanded: true,
                              decoration: InputDecoration(
                                labelText: 'Factura origen (completada) *',
                                hintText: state is ReadInvoiceLoading
                                    ? 'Cargando facturas...'
                                    : 'Selecciona una factura',
                              ),
                              items: invoices
                                  .map(
                                    (inv) => DropdownMenuItem<String>(
                                      value: inv.id,
                                      child: Text(
                                        '${inv.docNumber} · ${inv.clientInfo.fullName} · ${_formatCents(inv.total)}',
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ),
                                  )
                                  .toList(),
                              onChanged: (id) {
                                final match = invoices
                                    .where((i) => i.id == id)
                                    .firstOrNull;
                                _controller.selectInvoice(match);
                              },
                            );
                          },
                        ),
                        const SizedBox(height: 16),
                        if (selectedInvoice == null)
                          const EmptyState(
                            icon: Icons.receipt_long_outlined,
                            title: 'Selecciona una factura',
                            subtitle:
                                'Podrás elegir los ítems y cantidades a devolver.',
                          )
                        else if (selectedInvoice.saleItems.isEmpty)
                          const EmptyState(
                            icon: Icons.inventory_2_outlined,
                            title: 'Factura sin ítems',
                            subtitle: 'La factura seleccionada no tiene ítems.',
                          )
                        else ...[
                          Text(
                            'Ítems de ${selectedInvoice.docNumber}',
                            style: theme.textTheme.titleSmall?.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Card(
                            child: ListView.separated(
                              shrinkWrap: true,
                              physics: const NeverScrollableScrollPhysics(),
                              itemCount: selectedInvoice.saleItems.length,
                              separatorBuilder: (_, _) =>
                                  const Divider(height: 1),
                              itemBuilder: (context, index) {
                                final item = selectedInvoice.saleItems[index];
                                final currentQty = _controller.quantityForIndex(
                                  index,
                                );

                                return Padding(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 14,
                                    vertical: 10,
                                  ),
                                  child: Row(
                                    children: [
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              item.product.name,
                                              style: theme.textTheme.bodyMedium
                                                  ?.copyWith(
                                                    fontWeight: FontWeight.w600,
                                                  ),
                                            ),
                                            Text(
                                              'Facturado: ${item.quantity} · ${_formatCents(item.price)} c/u',
                                              style: theme.textTheme.bodySmall,
                                            ),
                                          ],
                                        ),
                                      ),
                                      IconButton(
                                        icon: const Icon(
                                          Icons.remove_circle_outline,
                                        ),
                                        onPressed: currentQty > 0
                                            ? () => _controller.setReturnQuantity(
                                                index,
                                                currentQty - 1,
                                              )
                                            : null,
                                      ),
                                      SizedBox(
                                        width: 36,
                                        child: Text(
                                          '$currentQty',
                                          textAlign: TextAlign.center,
                                          style: theme.textTheme.titleSmall
                                              ?.copyWith(
                                                fontWeight: FontWeight.w700,
                                              ),
                                        ),
                                      ),
                                      IconButton(
                                        icon: const Icon(
                                          Icons.add_circle_outline,
                                        ),
                                        onPressed: currentQty < item.quantity
                                            ? () => _controller.setReturnQuantity(
                                                index,
                                                currentQty + 1,
                                              )
                                            : null,
                                      ),
                                    ],
                                  ),
                                );
                              },
                            ),
                          ),
                          if (!validation.allowed &&
                              _controller.totalReturnedUnits > 0)
                            Padding(
                              padding: const EdgeInsets.only(top: 8),
                              child: Text(
                                validation.reason ?? '',
                                style: theme.textTheme.bodySmall?.copyWith(
                                  color: theme.colorScheme.error,
                                ),
                              ),
                            ),
                        ],
                        const SizedBox(height: 16),
                        TextField(
                          controller: _descriptionController,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText: 'Motivo / Descripción',
                            hintText: 'Notas opcionales de la devolución',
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
                        child: Text(
                          'Unidades: ${_controller.totalReturnedUnits} · Total estimado: ${_formatCents(_controller.totalAmount)}',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      TextButton(
                        onPressed: () => Navigator.of(context).pop(null),
                        child: const Text('Cancelar'),
                      ),
                      const SizedBox(width: 8),
                      OutlinedButton(
                        onPressed: _controller.canSubmit
                            ? () => _submit(DevolutionStatus.pending)
                            : null,
                        child: const Text('Guardar pendiente'),
                      ),
                      const SizedBox(width: 8),
                      FilledButton.icon(
                        onPressed: _controller.canSubmit
                            ? () => _submit(DevolutionStatus.completed)
                            : null,
                        icon: const Icon(Icons.check_circle_outline, size: 18),
                        label: const Text('Completar devolución'),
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
