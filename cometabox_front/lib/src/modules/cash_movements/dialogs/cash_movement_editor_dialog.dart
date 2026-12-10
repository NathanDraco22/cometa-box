import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/cash_movements_view_controller.dart';

/// Muestra el diálogo para crear un movimiento de caja o editar su razón.
///
/// Cuando [initial] no es nulo, solo permite editar `reason` (monto y tipo
/// son inmutables por contrato de dominio). Devuelve `true` si se guardó.
Future<bool?> showCashMovementEditorDialog(
  BuildContext context, {
  CashMovementInDb? initial,
}) async {
  final writeCubit = context.read<WriteCashMovementCubit>();

  return showDialog<bool?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) {
      return BlocProvider<WriteCashMovementCubit>.value(
        value: writeCubit,
        child: _CashMovementEditorDialog(initial: initial),
      );
    },
  );
}

class _CashMovementEditorDialog extends StatefulWidget {
  const _CashMovementEditorDialog({this.initial});

  final CashMovementInDb? initial;

  @override
  State<_CashMovementEditorDialog> createState() =>
      _CashMovementEditorDialogState();
}

class _CashMovementEditorDialogState extends State<_CashMovementEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final CashMovementsViewController _controller;
  String? _localError;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    _controller = CashMovementsViewController()..loadFrom(widget.initial);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    setState(() => _localError = null);
    if (!(_formKey.currentState?.validate() ?? false)) return;

    final writeCubit = context.read<WriteCashMovementCubit>();
    if (_isEditing) {
      await writeCubit.update(
        widget.initial!.id,
        _controller.toUpdateCashMovement(),
      );
      return;
    }

    final branchId = getIt.isRegistered<AppSessionCubit>()
        ? getIt<AppSessionCubit>().state.currentBranchId
        : 'ORIGIN_BRANCH';
    await writeCubit.create(
      _controller.toCreateCashMovement(branchId: branchId),
    );
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteCashMovementCubit, WriteCashMovementState>(
      listener: (context, state) {
        if (state is CashMovementCreated || state is CashMovementUpdated) {
          Navigator.of(context).pop(true);
        } else if (state is WriteCashMovementError) {
          setState(() => _localError = state.message);
        }
      },
      child: AlertDialog(
        title: Text(
          _isEditing
              ? 'Editar razón (${widget.initial!.docNumber})'
              : 'Nuevo movimiento de caja',
        ),
        content: SizedBox(
          width: 440,
          child: ListenableBuilder(
            listenable: _controller,
            builder: (context, _) {
              final isWriting =
                  context.watch<WriteCashMovementCubit>().state
                      is WritingCashMovement;

              return Form(
                key: _formKey,
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (_localError != null) ...[
                        ErrorBanner(message: _localError!),
                        const SizedBox(height: 12),
                      ],
                      SegmentedButton<CashMovementType>(
                        segments: const [
                          ButtonSegment(
                            value: CashMovementType.cashIn,
                            label: Text('Entrada'),
                            icon: Icon(Icons.arrow_downward, size: 18),
                          ),
                          ButtonSegment(
                            value: CashMovementType.cashOut,
                            label: Text('Salida'),
                            icon: Icon(Icons.arrow_upward, size: 18),
                          ),
                        ],
                        selected: {_controller.type},
                        onSelectionChanged: (_isEditing || isWriting)
                            ? null
                            : (selection) =>
                                  _controller.setType(selection.first),
                      ),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _controller.amountController,
                        enabled: !_isEditing && !isWriting,
                        keyboardType: const TextInputType.numberWithOptions(
                          decimal: true,
                        ),
                        inputFormatters: [
                          FilteringTextInputFormatter.allow(
                            RegExp(r'^\d*[\.,]?\d{0,2}'),
                          ),
                        ],
                        decoration: InputDecoration(
                          labelText: 'Monto',
                          prefixText: '\$ ',
                          helperText: _isEditing
                              ? 'El monto y el tipo no son editables'
                              : null,
                        ),
                        validator: (_) {
                          if (_isEditing) return null;
                          if (_controller.amountInCents <= 0) {
                            return 'El monto debe ser mayor a cero';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _controller.reasonController,
                        enabled: !isWriting,
                        maxLines: 3,
                        autofocus: _isEditing,
                        decoration: const InputDecoration(
                          labelText: 'Razón / concepto',
                          hintText: 'Ej. Fondo inicial, pago a proveedor...',
                        ),
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'La razón es obligatoria';
                          }
                          return null;
                        },
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(null),
            child: const Text('Cancelar'),
          ),
          BlocBuilder<WriteCashMovementCubit, WriteCashMovementState>(
            builder: (context, state) {
              final isWriting = state is WritingCashMovement;
              return FilledButton.icon(
                onPressed: isWriting ? null : _submit,
                icon: isWriting
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save_outlined, size: 18),
                label: Text(_isEditing ? 'Guardar razón' : 'Registrar'),
              );
            },
          ),
        ],
      ),
    );
  }
}
