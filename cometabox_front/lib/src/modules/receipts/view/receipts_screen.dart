import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/app_theme.dart';
import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../controllers/receipts_view_controller.dart';
import '../dialogs/create_receipt_dialog.dart';

class ReceiptsScreen extends StatelessWidget {
  const ReceiptsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider<ReadReceiptCubit>(
          create: (ctx) => ReadReceiptCubit(ctx.read<ReceiptsRepository>()),
        ),
        BlocProvider<WriteReceiptCubit>(
          create: (ctx) => WriteReceiptCubit(ctx.read<ReceiptsRepository>()),
        ),
        BlocProvider<ReadReceiptCancellationRequestCubit>(
          create: (ctx) => ReadReceiptCancellationRequestCubit(
            ctx.read<ReceiptCancellationRequestsRepository>(),
          ),
        ),
        BlocProvider<WriteReceiptCancellationRequestCubit>(
          create: (ctx) => WriteReceiptCancellationRequestCubit(
            ctx.read<ReceiptCancellationRequestsRepository>(),
          ),
        ),
        BlocProvider<ReadInvoiceCubit>(
          create: (ctx) => ReadInvoiceCubit(ctx.read<InvoicesRepository>()),
        ),
      ],
      child: const _RootScaffold(),
    );
  }
}

class _RootScaffold extends StatefulWidget {
  const _RootScaffold();

  @override
  State<_RootScaffold> createState() => _RootScaffoldState();
}

class _RootScaffoldState extends State<_RootScaffold> {
  late final ReceiptsViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = ReceiptsViewController();
    _loadInitialData();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  Future<void> _loadInitialData() async {
    await Future.wait([
      _loadReceipts(),
      _loadCancellationRequests(),
      _loadCreditInvoices(),
    ]);
  }

  Future<void> _loadReceipts() async {
    final readCubit = context.read<ReadReceiptCubit>();
    await readCubit.getAll();
    if (!mounted) return;
    await readCubit.getTotals();
  }

  Future<void> _loadCancellationRequests() async {
    await context.read<ReadReceiptCancellationRequestCubit>().getAll();
  }

  Future<void> _loadCreditInvoices() async {
    await context.read<ReadInvoiceCubit>().getAll(
      params: const InvoiceQueryParams(
        status: InvoiceStatus.completed,
        paymentType: PaymentType.credit,
        excludeCancelled: true,
      ),
    );
  }

  void _showSnackBar(String message, {bool isError = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: isError ? ColorPalette.error : null,
      ),
    );
  }

  Future<void> _openCreateReceiptDialog() async {
    final created = await showCreateReceiptDialog(context);
    if (created == true && mounted) {
      await _loadReceipts();
      await _loadCreditInvoices();
    }
  }

  Future<void> _promptCancelReceipt(ReceiptInDb receipt) async {
    final reason = await _showReasonDialog(
      title: 'Anular recibo ${receipt.docNumber}',
      hintText: 'Motivo de la anulación (opcional)',
      confirmLabel: 'Anular recibo',
      requiredReason: false,
      destructive: true,
    );
    if (reason == null || !mounted) return;
    await context.read<WriteReceiptCubit>().cancel(
      receipt.id,
      reason: reason.isEmpty ? null : reason,
    );
  }

  Future<void> _promptRequestCancellation(ReceiptInDb receipt) async {
    final reason = await _showReasonDialog(
      title: 'Solicitar anulación (${receipt.docNumber})',
      hintText: 'Describe el motivo de la solicitud',
      confirmLabel: 'Enviar solicitud',
      requiredReason: true,
      destructive: false,
    );
    if (reason == null || !mounted) return;
    await context.read<WriteReceiptCancellationRequestCubit>().create(
      CreateReceiptCancellationRequest(receiptId: receipt.id, reason: reason),
    );
  }

  Future<void> _promptApproveRequest(
    ReceiptCancellationRequestInDb request,
  ) async {
    final notes = await _showReasonDialog(
      title: 'Aprobar solicitud ${request.docNumber}',
      hintText: 'Notas de revisión (opcional)',
      confirmLabel: 'Aprobar',
      requiredReason: false,
      destructive: false,
    );
    if (notes == null || !mounted) return;
    await context.read<WriteReceiptCancellationRequestCubit>().approve(
      request.id,
      reviewNotes: notes,
    );
  }

  Future<void> _promptRejectRequest(
    ReceiptCancellationRequestInDb request,
  ) async {
    final notes = await _showReasonDialog(
      title: 'Rechazar solicitud ${request.docNumber}',
      hintText: 'Motivo del rechazo',
      confirmLabel: 'Rechazar',
      requiredReason: true,
      destructive: true,
    );
    if (notes == null || !mounted) return;
    await context.read<WriteReceiptCancellationRequestCubit>().reject(
      request.id,
      reviewNotes: notes,
    );
  }

  Future<String?> _showReasonDialog({
    required String title,
    required String hintText,
    required String confirmLabel,
    required bool requiredReason,
    required bool destructive,
  }) async {
    final textController = TextEditingController();
    final formKey = GlobalKey<FormState>();

    final result = await showDialog<String?>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: textController,
            maxLines: 3,
            autofocus: true,
            decoration: InputDecoration(hintText: hintText),
            validator: (val) {
              if (requiredReason && (val == null || val.trim().isEmpty)) {
                return 'Este campo es obligatorio';
              }
              return null;
            },
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(null),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            style: destructive
                ? FilledButton.styleFrom(
                    backgroundColor: Theme.of(ctx).colorScheme.error,
                  )
                : null,
            onPressed: () {
              if (formKey.currentState?.validate() ?? false) {
                Navigator.of(ctx).pop(textController.text.trim());
              }
            },
            child: Text(confirmLabel),
          ),
        ],
      ),
    );
    textController.dispose();
    return result;
  }

  @override
  Widget build(BuildContext context) {
    final isAdmin = getIt.isRegistered<AppSessionCubit>()
        ? getIt<AppSessionCubit>().state.isAdmin
        : false;

    return MultiBlocListener(
      listeners: [
        BlocListener<WriteReceiptCubit, WriteReceiptState>(
          listener: (context, state) {
            switch (state) {
              case ReceiptCreated(:final item):
                _showSnackBar('Recibo ${item.docNumber} registrado');
              case ReceiptCancelled(:final item):
                _showSnackBar('Recibo ${item.docNumber} anulado');
                _loadReceipts();
                _loadCreditInvoices();
              case WriteReceiptError(:final message):
                _showSnackBar(message, isError: true);
              default:
            }
          },
        ),
        BlocListener<
          WriteReceiptCancellationRequestCubit,
          WriteReceiptCancellationRequestState
        >(
          listener: (context, state) {
            switch (state) {
              case ReceiptCancellationRequestCreated(:final item):
                _showSnackBar('Solicitud ${item.docNumber} enviada');
              case ReceiptCancellationRequestApproved(:final item):
                _showSnackBar('Solicitud ${item.docNumber} aprobada');
                _loadReceipts();
                _loadCreditInvoices();
              case ReceiptCancellationRequestRejected(:final item):
                _showSnackBar('Solicitud ${item.docNumber} rechazada');
              case ReceiptCancellationRequestCancelled(:final item):
                _showSnackBar('Solicitud ${item.docNumber} cancelada');
              case WriteReceiptCancellationRequestError(:final message):
                _showSnackBar(message, isError: true);
              default:
            }
          },
        ),
      ],
      child: DefaultTabController(
        length: 2,
        child: Scaffold(
          body: Column(
            children: [
              PageHeader(
                title: 'Recibos',
                subtitle:
                    'Cobros y abonos a facturas a crédito y solicitudes de anulación',
                actions: [
                  OutlinedButton.icon(
                    onPressed: _loadInitialData,
                    icon: const Icon(Icons.refresh, size: 18),
                    label: const Text('Actualizar'),
                  ),
                  FilledButton.icon(
                    onPressed: _openCreateReceiptDialog,
                    icon: const Icon(Icons.add, size: 18),
                    label: const Text('Nuevo abono'),
                  ),
                ],
              ),
              Container(
                color: Theme.of(context).colorScheme.surfaceContainerLowest,
                child: const TabBar(
                  tabs: [
                    Tab(text: 'Recibos'),
                    Tab(text: 'Solicitudes de anulación'),
                  ],
                ),
              ),
              Expanded(
                child: TabBarView(
                  children: [
                    _ReceiptsTab(
                      viewController: _viewController,
                      isAdmin: isAdmin,
                      onRefresh: _loadReceipts,
                      onCancelReceipt: _promptCancelReceipt,
                      onRequestCancellation: _promptRequestCancellation,
                    ),
                    _CancellationRequestsTab(
                      viewController: _viewController,
                      isAdmin: isAdmin,
                      onRefresh: _loadCancellationRequests,
                      onApprove: _promptApproveRequest,
                      onReject: _promptRejectRequest,
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ReceiptsTab extends StatelessWidget {
  const _ReceiptsTab({
    required this.viewController,
    required this.isAdmin,
    required this.onRefresh,
    required this.onCancelReceipt,
    required this.onRequestCancellation,
  });

  final ReceiptsViewController viewController;
  final bool isAdmin;
  final Future<void> Function() onRefresh;
  final Future<void> Function(ReceiptInDb receipt) onCancelReceipt;
  final Future<void> Function(ReceiptInDb receipt) onRequestCancellation;

  String _formatCents(int cents) => '\$${(cents / 100).toStringAsFixed(2)}';

  String _formatDate(int millis) {
    if (millis <= 0) return '-';
    return DateFormat(
      'dd/MM/yyyy HH:mm',
    ).format(DateTime.fromMillisecondsSinceEpoch(millis));
  }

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

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        children: [
          BlocBuilder<ReadReceiptCubit, ReadReceiptState>(
            builder: (context, state) {
              final totals = state is ReadReceiptSuccess ? state.totals : null;
              final items = state is ReadReceiptSuccess
                  ? state.items
                  : const <ReceiptInDb>[];
              final activeItems = items.where((r) => !r.isCancelled).toList();
              final totalCount = totals?.count ?? activeItems.length;
              final totalAmount =
                  totals?.total ??
                  activeItems.fold<int>(0, (sum, r) => sum + r.total);

              return Row(
                children: [
                  Expanded(
                    child: _SummaryCard(
                      label: 'Recibos activos',
                      value: '$totalCount',
                      icon: Icons.receipt_long_outlined,
                      color: ColorPalette.primary,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: _SummaryCard(
                      label: 'Total recaudado',
                      value: _formatCents(totalAmount),
                      icon: Icons.payments_outlined,
                      color: ColorPalette.success,
                    ),
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 16),
          ListenableBuilder(
            listenable: viewController,
            builder: (context, _) {
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  SearchFieldDebounced(
                    controller: viewController.searchController,
                    hintText: 'Buscar por folio, cliente, factura o referencia',
                    onChanged: viewController.setSearchQuery,
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      ChoiceChip(
                        label: const Text('Todos'),
                        selected: viewController.paymentMethodFilter == null,
                        onSelected: (_) =>
                            viewController.setPaymentMethodFilter(null),
                      ),
                      ...PaymentMethod.values.map(
                        (method) => ChoiceChip(
                          label: Text(_paymentMethodLabel(method)),
                          selected:
                              viewController.paymentMethodFilter == method,
                          onSelected: (_) =>
                              viewController.setPaymentMethodFilter(method),
                        ),
                      ),
                    ],
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 16),
          Expanded(
            child: BlocBuilder<ReadReceiptCubit, ReadReceiptState>(
              builder: (context, state) {
                if (state is ReadReceiptLoading) {
                  return const Center(child: CircularProgressIndicator());
                }
                if (state is ReadReceiptError) {
                  return Center(
                    child: ErrorBanner(
                      message: state.message,
                      onRetry: onRefresh,
                    ),
                  );
                }

                final items = state is ReadReceiptSuccess
                    ? state.items
                    : const <ReceiptInDb>[];

                return ListenableBuilder(
                  listenable: viewController,
                  builder: (context, _) {
                    final filtered = viewController.filterReceipts(items);
                    if (filtered.isEmpty) {
                      return const EmptyState(
                        icon: Icons.receipt_long_outlined,
                        title: 'Sin recibos para mostrar',
                        subtitle:
                            'Registra un abono a una factura a crédito o ajusta los filtros.',
                      );
                    }

                    return RefreshIndicator(
                      onRefresh: onRefresh,
                      child: ListView.separated(
                        itemCount: filtered.length,
                        separatorBuilder: (_, _) => const SizedBox(height: 10),
                        itemBuilder: (context, index) {
                          final receipt = filtered[index];
                          final invoiceSummary = receipt.appliedInvoices
                              .map(
                                (a) =>
                                    '${a.docNumber} (${_formatCents(a.amountApplied)})',
                              )
                              .join(', ');

                          return Card(
                            child: Padding(
                              padding: const EdgeInsets.all(14),
                              child: Row(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Wrap(
                                          spacing: 8,
                                          runSpacing: 6,
                                          crossAxisAlignment:
                                              WrapCrossAlignment.center,
                                          children: [
                                            Text(
                                              receipt.docNumber.isNotEmpty
                                                  ? receipt.docNumber
                                                  : receipt.id,
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .titleMedium
                                                  ?.copyWith(
                                                    fontWeight: FontWeight.w700,
                                                  ),
                                            ),
                                            if (receipt.isCancelled)
                                              const StatusBadge(
                                                label: 'Anulado',
                                                color: ColorPalette.error,
                                              )
                                            else if (receipt.isMixedPayment)
                                              const StatusBadge(
                                                label: 'Pago mixto',
                                                color: ColorPalette.warning,
                                              )
                                            else
                                              const StatusBadge(
                                                label: 'Activo',
                                                color: ColorPalette.success,
                                              ),
                                            StatusBadge(
                                              label: _paymentMethodLabel(
                                                receipt.paymentMethod,
                                              ),
                                              color: ColorPalette.primary,
                                            ),
                                          ],
                                        ),
                                        const SizedBox(height: 6),
                                        Text(
                                          receipt.clientInfo.fullName.isNotEmpty
                                              ? receipt.clientInfo.fullName
                                              : 'Cliente ${receipt.clientId}',
                                          style: Theme.of(
                                            context,
                                          ).textTheme.bodyMedium,
                                        ),
                                        if (invoiceSummary.isNotEmpty) ...[
                                          const SizedBox(height: 2),
                                          Text(
                                            'Facturas: $invoiceSummary',
                                            style: Theme.of(context)
                                                .textTheme
                                                .bodySmall
                                                ?.copyWith(
                                                  color: ColorPalette
                                                      .onSurfaceVariant,
                                                ),
                                          ),
                                        ],
                                        if (receipt
                                            .bankReference
                                            .isNotEmpty) ...[
                                          const SizedBox(height: 2),
                                          Text(
                                            'Ref: ${receipt.bankReference}',
                                            style: Theme.of(context)
                                                .textTheme
                                                .bodySmall
                                                ?.copyWith(
                                                  color: ColorPalette
                                                      .onSurfaceVariant,
                                                ),
                                          ),
                                        ],
                                        const SizedBox(height: 4),
                                        Text(
                                          _formatDate(receipt.createdAt),
                                          style: Theme.of(context)
                                              .textTheme
                                              .bodySmall
                                              ?.copyWith(
                                                color: ColorPalette
                                                    .onSurfaceVariant,
                                              ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Column(
                                    crossAxisAlignment: CrossAxisAlignment.end,
                                    children: [
                                      Text(
                                        _formatCents(receipt.total),
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleMedium
                                            ?.copyWith(
                                              fontWeight: FontWeight.w700,
                                            ),
                                      ),
                                      const SizedBox(height: 8),
                                      if (!receipt.isCancelled &&
                                          !receipt.isMixedPayment)
                                        isAdmin
                                            ? OutlinedButton.icon(
                                                onPressed: () =>
                                                    onCancelReceipt(receipt),
                                                icon: const Icon(
                                                  Icons.cancel_outlined,
                                                  size: 16,
                                                ),
                                                label: const Text('Anular'),
                                              )
                                            : OutlinedButton.icon(
                                                onPressed: () =>
                                                    onRequestCancellation(
                                                      receipt,
                                                    ),
                                                icon: const Icon(
                                                  Icons.report_problem_outlined,
                                                  size: 16,
                                                ),
                                                label: const Text(
                                                  'Solicitar anulación',
                                                ),
                                              ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    );
                  },
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _CancellationRequestsTab extends StatelessWidget {
  const _CancellationRequestsTab({
    required this.viewController,
    required this.isAdmin,
    required this.onRefresh,
    required this.onApprove,
    required this.onReject,
  });

  final ReceiptsViewController viewController;
  final bool isAdmin;
  final Future<void> Function() onRefresh;
  final Future<void> Function(ReceiptCancellationRequestInDb request) onApprove;
  final Future<void> Function(ReceiptCancellationRequestInDb request) onReject;

  String _formatCents(int cents) => '\$${(cents / 100).toStringAsFixed(2)}';

  String _formatDate(int millis) {
    if (millis <= 0) return '-';
    return DateFormat(
      'dd/MM/yyyy HH:mm',
    ).format(DateTime.fromMillisecondsSinceEpoch(millis));
  }

  (String, Color) _statusMeta(String status) {
    return switch (status) {
      CancellationRequestStatus.pending => ('Pendiente', ColorPalette.warning),
      CancellationRequestStatus.approved => ('Aprobada', ColorPalette.success),
      CancellationRequestStatus.rejected => ('Rechazada', ColorPalette.error),
      CancellationRequestStatus.cancelled => (
        'Cancelada',
        ColorPalette.secondary,
      ),
      _ => (status, ColorPalette.secondary),
    };
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          ListenableBuilder(
            listenable: viewController,
            builder: (context, _) {
              return Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('Todas'),
                    selected: viewController.requestStatusFilter == null,
                    onSelected: (_) =>
                        viewController.setRequestStatusFilter(null),
                  ),
                  ...CancellationRequestStatus.values.map((status) {
                    final (label, _) = _statusMeta(status);
                    return ChoiceChip(
                      label: Text(label),
                      selected: viewController.requestStatusFilter == status,
                      onSelected: (_) =>
                          viewController.setRequestStatusFilter(status),
                    );
                  }),
                ],
              );
            },
          ),
          const SizedBox(height: 16),
          Expanded(
            child:
                BlocBuilder<
                  ReadReceiptCancellationRequestCubit,
                  ReadReceiptCancellationRequestState
                >(
                  builder: (context, state) {
                    if (state is ReadReceiptCancellationRequestLoading) {
                      return const Center(child: CircularProgressIndicator());
                    }
                    if (state is ReadReceiptCancellationRequestError) {
                      return Center(
                        child: ErrorBanner(
                          message: state.message,
                          onRetry: onRefresh,
                        ),
                      );
                    }

                    final items = state is ReadReceiptCancellationRequestSuccess
                        ? state.items
                        : const <ReceiptCancellationRequestInDb>[];

                    return ListenableBuilder(
                      listenable: viewController,
                      builder: (context, _) {
                        final filtered = viewController.filterRequests(items);
                        if (filtered.isEmpty) {
                          return const EmptyState(
                            icon: Icons.rule_folder_outlined,
                            title: 'Sin solicitudes de anulación',
                            subtitle:
                                'Las solicitudes enviadas por los usuarios aparecerán aquí.',
                          );
                        }

                        return RefreshIndicator(
                          onRefresh: onRefresh,
                          child: ListView.separated(
                            itemCount: filtered.length,
                            separatorBuilder: (_, _) =>
                                const SizedBox(height: 10),
                            itemBuilder: (context, index) {
                              final req = filtered[index];
                              final (statusLabel, statusColor) = _statusMeta(
                                req.status,
                              );

                              return Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(14),
                                  child: Row(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                            Wrap(
                                              spacing: 8,
                                              runSpacing: 6,
                                              crossAxisAlignment:
                                                  WrapCrossAlignment.center,
                                              children: [
                                                Text(
                                                  req.docNumber.isNotEmpty
                                                      ? req.docNumber
                                                      : req.id,
                                                  style: Theme.of(context)
                                                      .textTheme
                                                      .titleMedium
                                                      ?.copyWith(
                                                        fontWeight:
                                                            FontWeight.w700,
                                                      ),
                                                ),
                                                StatusBadge(
                                                  label: statusLabel,
                                                  color: statusColor,
                                                ),
                                              ],
                                            ),
                                            const SizedBox(height: 6),
                                            Text(
                                              'Recibo: ${req.receiptDocNumber.isNotEmpty ? req.receiptDocNumber : req.receiptId} · ${_formatCents(req.receiptTotal)}',
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .bodyMedium
                                                  ?.copyWith(
                                                    fontWeight: FontWeight.w600,
                                                  ),
                                            ),
                                            const SizedBox(height: 2),
                                            Text(
                                              'Motivo: ${req.reason}',
                                              style: Theme.of(
                                                context,
                                              ).textTheme.bodyMedium,
                                            ),
                                            const SizedBox(height: 4),
                                            Text(
                                              'Solicitado por ${req.requestedBy.fullName.isNotEmpty ? req.requestedBy.fullName : req.requestedBy.username} · ${_formatDate(req.createdAt)}',
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .bodySmall
                                                  ?.copyWith(
                                                    color: ColorPalette
                                                        .onSurfaceVariant,
                                                  ),
                                            ),
                                            if (req.reviewNotes != null &&
                                                req.reviewNotes!
                                                    .trim()
                                                    .isNotEmpty) ...[
                                              const SizedBox(height: 4),
                                              Text(
                                                'Revisión: ${req.reviewNotes}',
                                                style: Theme.of(context)
                                                    .textTheme
                                                    .bodySmall
                                                    ?.copyWith(
                                                      color: ColorPalette
                                                          .onSurfaceVariant,
                                                    ),
                                              ),
                                            ],
                                          ],
                                        ),
                                      ),
                                      if (req.isPending) ...[
                                        const SizedBox(width: 12),
                                        if (isAdmin)
                                          Wrap(
                                            spacing: 8,
                                            children: [
                                              OutlinedButton(
                                                onPressed: () => onReject(req),
                                                child: const Text('Rechazar'),
                                              ),
                                              FilledButton(
                                                onPressed: () => onApprove(req),
                                                child: const Text('Aprobar'),
                                              ),
                                            ],
                                          )
                                        else
                                          OutlinedButton(
                                            onPressed: () => context
                                                .read<
                                                  WriteReceiptCancellationRequestCubit
                                                >()
                                                .cancel(req.id),
                                            child: const Text('Cancelar'),
                                          ),
                                      ],
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        );
                      },
                    );
                  },
                ),
          ),
        ],
      ),
    );
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: color.withAlpha(24),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(icon, color: color, size: 22),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: ColorPalette.onSurfaceVariant,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    value,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
