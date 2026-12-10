import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/products_view_controller.dart';

/// Muestra el diálogo para ajustar manualmente el stock de un producto físico
/// (`ProductType.item`) en la sucursal activa.
Future<ProductInDb?> showAdjustStockDialog(
  BuildContext context,
  ProductInDb product,
) {
  final writeCubit = context.read<WriteProductCubit>();
  return showDialog<ProductInDb?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) => BlocProvider.value(
      value: writeCubit,
      child: _AdjustStockDialog(product: product),
    ),
  );
}

class _AdjustStockDialog extends StatefulWidget {
  const _AdjustStockDialog({required this.product});

  final ProductInDb product;

  @override
  State<_AdjustStockDialog> createState() => _AdjustStockDialogState();
}

class _AdjustStockDialogState extends State<_AdjustStockDialog> {
  final _formKey = GlobalKey<FormState>();
  late final ProductsViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = ProductsViewController()..resetStockAdjustment();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    final decision = _controller.validateStockAdjustment(widget.product);
    if (!decision.allowed) return;

    context.read<WriteProductCubit>().adjustStock(
      widget.product.id,
      _controller.stockDelta,
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final sessionState = getIt<AppSessionCubit>().state;
    final branchLabel =
        sessionState.currentBranch?.name ?? sessionState.currentBranchId;

    return BlocConsumer<WriteProductCubit, WriteProductState>(
      listener: (context, state) {
        if (state is ProductUpdated) {
          Navigator.of(context).pop(state.item);
        }
      },
      builder: (context, state) {
        final isSaving = state is WritingProduct;
        final errorMessage = state is WriteProductError ? state.message : null;

        return AlertDialog(
          title: const Text('Ajustar stock'),
          content: SizedBox(
            width: 420,
            child: Form(
              key: _formKey,
              child: ListenableBuilder(
                listenable: _controller,
                builder: (context, _) {
                  final currentQty = widget.product.account.quantity;
                  final delta = _controller.stockDelta;
                  final resultingQty = currentQty + delta;
                  final policyDecision = _controller.validateStockAdjustment(
                    widget.product,
                  );

                  return Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (errorMessage != null) ...[
                        ErrorBanner(message: errorMessage),
                        const SizedBox(height: 12),
                      ],
                      Text(
                        widget.product.name,
                        style: theme.textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Código: ${widget.product.displayCode} · Sucursal: $branchLabel',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(height: 14),
                      SegmentedButton<bool>(
                        segments: const [
                          ButtonSegment<bool>(
                            value: true,
                            icon: Icon(Icons.add),
                            label: Text('Entrada (+)'),
                          ),
                          ButtonSegment<bool>(
                            value: false,
                            icon: Icon(Icons.remove),
                            label: Text('Salida (-)'),
                          ),
                        ],
                        selected: {_controller.isStockAddition},
                        onSelectionChanged: isSaving
                            ? null
                            : (selection) {
                                _controller.setIsStockAddition(selection.first);
                              },
                      ),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _controller.stockDeltaController,
                        enabled: !isSaving,
                        keyboardType: TextInputType.number,
                        decoration: InputDecoration(
                          labelText: 'Cantidad (${widget.product.unitName})',
                          hintText: 'Ej. 5',
                        ),
                        onChanged: (_) => setState(() {}),
                        validator: (value) {
                          final parsed = int.tryParse(value?.trim() ?? '');
                          if (parsed == null || parsed <= 0) {
                            return 'Ingresa una cantidad entera mayor a 0';
                          }
                          if (!policyDecision.allowed) {
                            return policyDecision.reason;
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 14),
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.surfaceContainerLow,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(
                            color: theme.colorScheme.outlineVariant,
                          ),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'Actual: $currentQty',
                              style: theme.textTheme.bodyMedium,
                            ),
                            Text(
                              'Resultante: $resultingQty',
                              style: theme.textTheme.bodyMedium?.copyWith(
                                fontWeight: FontWeight.w700,
                                color: resultingQty < 0
                                    ? theme.colorScheme.error
                                    : theme.colorScheme.onSurface,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  );
                },
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: isSaving
                  ? null
                  : () => Navigator.of(context).pop(null),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              onPressed: isSaving || !widget.product.tracksInventory
                  ? null
                  : _submit,
              child: isSaving
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('Aplicar ajuste'),
            ),
          ],
        );
      },
    );
  }
}
