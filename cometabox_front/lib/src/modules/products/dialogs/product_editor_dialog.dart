import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/products_view_controller.dart';

/// Muestra el diálogo para crear o editar un producto y los valores de cuenta
/// (costo, precios y stock) de la sucursal activa.
Future<ProductInDb?> showProductEditorDialog(
  BuildContext context, {
  ProductInDb? initial,
}) {
  final writeCubit = context.read<WriteProductCubit>();
  return showDialog<ProductInDb?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) => BlocProvider.value(
      value: writeCubit,
      child: _ProductEditorDialog(initial: initial),
    ),
  );
}

class _ProductEditorDialog extends StatefulWidget {
  const _ProductEditorDialog({this.initial});

  final ProductInDb? initial;

  @override
  State<_ProductEditorDialog> createState() => _ProductEditorDialogState();
}

class _ProductEditorDialogState extends State<_ProductEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final ProductsViewController _controller;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    _controller = ProductsViewController()..loadProduct(widget.initial);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    final writeCubit = context.read<WriteProductCubit>();
    if (_isEditing) {
      writeCubit.update(widget.initial!.id, _controller.toUpdateProduct());
    } else {
      writeCubit.create(_controller.toCreateProduct());
    }
  }

  String? _validateDecimal(String? value) {
    final text = value?.trim().replaceAll(',', '.') ?? '';
    if (text.isEmpty) return 'Requerido';
    final parsed = double.tryParse(text);
    if (parsed == null || parsed < 0) {
      return 'Monto inválido';
    }
    return null;
  }

  String? _validateQuantity(String? value) {
    if (!_controller.tracksInventory) return null;
    final text = value?.trim() ?? '';
    if (text.isEmpty) return 'Requerido';
    final parsed = int.tryParse(text);
    if (parsed == null || parsed < 0) {
      return 'Cantidad inválida';
    }
    return null;
  }

  @override
  Widget build(BuildContext context) {
    final sessionState = getIt<AppSessionCubit>().state;
    final branchLabel =
        sessionState.currentBranch?.name ?? sessionState.currentBranchId;

    return BlocConsumer<WriteProductCubit, WriteProductState>(
      listener: (context, state) {
        switch (state) {
          case ProductCreated(:final item):
          case ProductUpdated(:final item):
            Navigator.of(context).pop(item);
          default:
        }
      },
      builder: (context, state) {
        final isSaving = state is WritingProduct;
        final errorMessage = state is WriteProductError ? state.message : null;

        return AlertDialog(
          title: Text(_isEditing ? 'Editar producto' : 'Nuevo producto'),
          content: SizedBox(
            width: 540,
            child: Form(
              key: _formKey,
              child: ListenableBuilder(
                listenable: _controller,
                builder: (context, _) {
                  return SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        if (errorMessage != null) ...[
                          ErrorBanner(message: errorMessage),
                          const SizedBox(height: 12),
                        ],
                        TextFormField(
                          controller: _controller.nameController,
                          enabled: !isSaving,
                          decoration: const InputDecoration(
                            labelText: 'Nombre *',
                            hintText: 'Ej. Shampoo hidratante 500 ml',
                          ),
                          validator: (value) {
                            if (value == null || value.trim().isEmpty) {
                              return 'El nombre es obligatorio';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: _controller.skuController,
                                enabled: !isSaving,
                                decoration: const InputDecoration(
                                  labelText: 'Código / SKU',
                                  hintText: 'Ej. SKU-001',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: DropdownButtonFormField<ProductType>(
                                initialValue: _controller.productType,
                                decoration: const InputDecoration(
                                  labelText: 'Tipo',
                                ),
                                items: const [
                                  DropdownMenuItem(
                                    value: ProductType.item,
                                    child: Text('Producto (inventario)'),
                                  ),
                                  DropdownMenuItem(
                                    value: ProductType.service,
                                    child: Text('Servicio'),
                                  ),
                                  DropdownMenuItem(
                                    value: ProductType.nonInventory,
                                    child: Text('No inventariable'),
                                  ),
                                ],
                                onChanged: isSaving
                                    ? null
                                    : (value) {
                                        if (value != null) {
                                          _controller.setProductType(value);
                                        }
                                      },
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _controller.descriptionController,
                          enabled: !isSaving,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText: 'Descripción',
                            hintText: 'Opcional',
                          ),
                        ),
                        const SizedBox(height: 16),
                        Text(
                          'Cuenta de sucursal activa ($branchLabel)',
                          style: Theme.of(context).textTheme.titleSmall
                              ?.copyWith(fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 10),
                        Row(
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: _controller.costController,
                                enabled: !isSaving,
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                decoration: const InputDecoration(
                                  labelText: 'Costo',
                                  prefixText: '\$ ',
                                ),
                                validator: _validateDecimal,
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: TextFormField(
                                controller: _controller.quantityController,
                                enabled:
                                    !isSaving && _controller.tracksInventory,
                                keyboardType: TextInputType.number,
                                decoration: InputDecoration(
                                  labelText: 'Stock inicial / actual',
                                  helperText: _controller.tracksInventory
                                      ? null
                                      : 'No aplica a este tipo',
                                ),
                                validator: _validateQuantity,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: _controller.price1Controller,
                                enabled: !isSaving,
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                decoration: const InputDecoration(
                                  labelText: 'Precio 1',
                                  prefixText: '\$ ',
                                ),
                                validator: _validateDecimal,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: TextFormField(
                                controller: _controller.price2Controller,
                                enabled: !isSaving,
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                decoration: const InputDecoration(
                                  labelText: 'Precio 2',
                                  prefixText: '\$ ',
                                ),
                                validator: _validateDecimal,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: TextFormField(
                                controller: _controller.price3Controller,
                                enabled: !isSaving,
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                decoration: const InputDecoration(
                                  labelText: 'Precio 3',
                                  prefixText: '\$ ',
                                ),
                                validator: _validateDecimal,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        SwitchListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Producto activo'),
                          value: _controller.isActive,
                          onChanged: isSaving ? null : _controller.setIsActive,
                        ),
                      ],
                    ),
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
              onPressed: isSaving ? null : _submit,
              child: isSaving
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(_isEditing ? 'Guardar cambios' : 'Crear producto'),
            ),
          ],
        );
      },
    );
  }
}
