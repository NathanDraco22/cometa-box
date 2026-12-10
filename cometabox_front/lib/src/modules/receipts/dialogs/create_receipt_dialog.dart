import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/receipts_view_controller.dart';

/// Muestra el diálogo para registrar un abono/recibo sobre una factura a crédito.
///
/// Devuelve `true` si el recibo se creó con éxito, o `null` si se canceló.
Future<bool?> showCreateReceiptDialog(BuildContext context) async {
  final readInvoiceCubit = context.read<ReadInvoiceCubit>();
  final writeReceiptCubit = context.read<WriteReceiptCubit>();

  return showDialog<bool?>(
    context: context,
    barrierDismissible: false,
    builder: (dialogContext) {
      return MultiBlocProvider(
        providers: [
          BlocProvider<ReadInvoiceCubit>.value(value: readInvoiceCubit),
          BlocProvider<WriteReceiptCubit>.value(value: writeReceiptCubit),
        ],
        child: const _CreateReceiptDialog(),
      );
    },
  );
}

class _CreateReceiptDialog extends StatefulWidget {
  const _CreateReceiptDialog();

  @override
  State<_CreateReceiptDialog> createState() => _CreateReceiptDialogState();
}

class _CreateReceiptDialogState extends State<_CreateReceiptDialog> {
  final _formKey = GlobalKey<FormState>();
  late final ReceiptsViewController _controller;
  String? _localError;

  @override
  void initState() {
    super.initState();
    _controller = ReceiptsViewController();
    final invoiceState = context.read<ReadInvoiceCubit>().state;
    if (invoiceState is! ReadInvoiceSuccess) {
      context.read<ReadInvoiceCubit>().getAll(
        params: const InvoiceQueryParams(
          status: InvoiceStatus.completed,
          paymentType: PaymentType.credit,
          excludeCancelled: true,
        ),
      );
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  String _formatCents(int cents) => '\$${(cents / 100).toStringAsFixed(2)}';

  String _paymentMethodLabel(String method) {
    return switch (method) {
      PaymentMethod.cash => 'Efectivo',
      PaymentMethod.transfer => 'Transferencia',
      PaymentMethod.card => 'Tarjeta',
      PaymentMethod.check => 'Cheque',
      PaymentMethod.other => 'Otro',
      _ => method,
    };
  }

  Future<void> _submit() async {
    setState(() => _localError = null);
    if (!(_formKey.currentState?.validate() ?? false)) return;

    final branchId = getIt.isRegistered<AppSessionCubit>()
        ? getIt<AppSessionCubit>().state.currentBranchId
        : null;
    final dto = _controller.toCreateReceipt(branchId: branchId);
    if (dto == null) {
      setState(() {
        _localError = 'Selecciona una factura y un monto válido.';
      });
      return;
    }

    await context.read<WriteReceiptCubit>().create(dto);
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteReceiptCubit, WriteReceiptState>(
      listener: (context, state) {
        if (state is ReceiptCreated) {
          Navigator.of(context).pop(true);
        } else if (state is WriteReceiptError) {
          setState(() => _localError = state.message);
        }
      },
      child: AlertDialog(
        title: const Text('Registrar abono / recibo'),
        content: SizedBox(
          width: 480,
          child: ListenableBuilder(
            listenable: _controller,
            builder: (context, _) {
              final isWriting =
                  context.watch<WriteReceiptCubit>().state is WritingReceipt;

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
                      BlocBuilder<ReadInvoiceCubit, ReadInvoiceState>(
                        builder: (context, state) {
                          if (state is ReadInvoiceLoading) {
                            return const Padding(
                              padding: EdgeInsets.symmetric(vertical: 16),
                              child: Center(child: CircularProgressIndicator()),
                            );
                          }
                          if (state is ReadInvoiceError) {
                            return ErrorBanner(
                              message: state.message,
                              onRetry: () =>
                                  context.read<ReadInvoiceCubit>().getAll(
                                    params: const InvoiceQueryParams(
                                      status: InvoiceStatus.completed,
                                      paymentType: PaymentType.credit,
                                      excludeCancelled: true,
                                    ),
                                  ),
                            );
                          }

                          final allInvoices = state is ReadInvoiceSuccess
                              ? state.items
                              : const <InvoiceInDb>[];
                          final creditInvoices = _controller
                              .filterPendingCreditInvoices(allInvoices);

                          if (creditInvoices.isEmpty) {
                            return const Padding(
                              padding: EdgeInsets.symmetric(vertical: 8),
                              child: Text(
                                'No hay facturas a crédito con saldo pendiente.',
                              ),
                            );
                          }

                          final selected =
                              creditInvoices.any(
                                (i) => i.id == _controller.selectedInvoice?.id,
                              )
                              ? creditInvoices.firstWhere(
                                  (i) =>
                                      i.id == _controller.selectedInvoice?.id,
                                )
                              : null;

                          return DropdownButtonFormField<InvoiceInDb>(
                            initialValue: selected,
                            isExpanded: true,
                            decoration: const InputDecoration(
                              labelText: 'Factura a crédito',
                              hintText: 'Selecciona una factura pendiente',
                            ),
                            items: creditInvoices.map((inv) {
                              final clientName =
                                  inv.clientInfo.fullName.isNotEmpty
                                  ? inv.clientInfo.fullName
                                  : 'Cliente';
                              return DropdownMenuItem<InvoiceInDb>(
                                value: inv,
                                child: Text(
                                  '${inv.docNumber} · $clientName · Saldo: ${_formatCents(inv.totalRemaining)}',
                                  overflow: TextOverflow.ellipsis,
                                ),
                              );
                            }).toList(),
                            onChanged: isWriting
                                ? null
                                : (inv) => _controller.selectInvoice(inv),
                            validator: (val) => val == null
                                ? 'Selecciona una factura pendiente'
                                : null,
                          );
                        },
                      ),
                      if (_controller.selectedInvoice != null) ...[
                        const SizedBox(height: 8),
                        Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: Theme.of(
                              context,
                            ).colorScheme.surfaceContainerLow,
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                'Total factura: ${_formatCents(_controller.selectedInvoice!.total)}',
                                style: Theme.of(context).textTheme.bodySmall,
                              ),
                              Text(
                                'Pendiente: ${_formatCents(_controller.selectedInvoice!.totalRemaining)}',
                                style: Theme.of(context).textTheme.bodySmall
                                    ?.copyWith(fontWeight: FontWeight.w700),
                              ),
                            ],
                          ),
                        ),
                      ],
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _controller.amountController,
                        enabled: !isWriting,
                        keyboardType: const TextInputType.numberWithOptions(
                          decimal: true,
                        ),
                        inputFormatters: [
                          FilteringTextInputFormatter.allow(
                            RegExp(r'^\d*[\.,]?\d{0,2}'),
                          ),
                        ],
                        decoration: const InputDecoration(
                          labelText: 'Monto a abonar',
                          prefixText: '\$ ',
                        ),
                        onChanged: (_) => _controller.notifyFormChanged(),
                        validator: (value) {
                          final cents = _controller.amountInCents;
                          if (cents <= 0) {
                            return 'Ingresa un monto mayor a cero';
                          }
                          final selected = _controller.selectedInvoice;
                          if (selected != null &&
                              cents > selected.totalRemaining) {
                            return 'El abono no puede superar el saldo pendiente';
                          }
                          return null;
                        },
                      ),
                      const SizedBox(height: 14),
                      DropdownButtonFormField<String>(
                        initialValue: _controller.paymentMethod,
                        decoration: const InputDecoration(
                          labelText: 'Método de pago',
                        ),
                        items: PaymentMethod.values
                            .map(
                              (m) => DropdownMenuItem(
                                value: m,
                                child: Text(_paymentMethodLabel(m)),
                              ),
                            )
                            .toList(),
                        onChanged: isWriting
                            ? null
                            : (val) {
                                if (val != null) {
                                  _controller.setPaymentMethod(val);
                                }
                              },
                      ),
                      if (_controller.requiresBankReference) ...[
                        const SizedBox(height: 14),
                        TextFormField(
                          controller: _controller.bankReferenceController,
                          enabled: !isWriting,
                          decoration: const InputDecoration(
                            labelText: 'Referencia bancaria',
                            hintText: 'Número de autorización o transferencia',
                          ),
                          onChanged: (_) => _controller.notifyFormChanged(),
                          validator: (value) {
                            if (_controller.requiresBankReference &&
                                (value == null || value.trim().isEmpty)) {
                              return 'La referencia bancaria es obligatoria';
                            }
                            return null;
                          },
                        ),
                      ],
                      const SizedBox(height: 14),
                      TextFormField(
                        controller: _controller.notesController,
                        enabled: !isWriting,
                        maxLines: 2,
                        decoration: const InputDecoration(
                          labelText: 'Notas (opcional)',
                          hintText: 'Observaciones del abono',
                        ),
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
          BlocBuilder<WriteReceiptCubit, WriteReceiptState>(
            builder: (context, state) {
              final isWriting = state is WritingReceipt;
              return FilledButton.icon(
                onPressed: isWriting ? null : _submit,
                icon: isWriting
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.check, size: 18),
                label: const Text('Registrar abono'),
              );
            },
          ),
        ],
      ),
    );
  }
}
