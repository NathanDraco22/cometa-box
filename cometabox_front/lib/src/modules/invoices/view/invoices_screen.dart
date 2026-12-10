import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/app_theme.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/invoices_view_controller.dart';
import '../dialogs/create_invoice_dialog.dart';

class InvoicesScreen extends StatelessWidget {
  const InvoicesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadInvoiceCubit(
            RepositoryProvider.of<InvoicesRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteInvoiceCubit(
            RepositoryProvider.of<InvoicesRepository>(ctx),
          ),
        ),
        BlocProvider(
          create: (ctx) => ReadInvoiceCancellationRequestCubit(
            RepositoryProvider.of<InvoiceCancellationRequestsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteInvoiceCancellationRequestCubit(
            RepositoryProvider.of<InvoiceCancellationRequestsRepository>(ctx),
          ),
        ),
        BlocProvider(
          create: (ctx) => ReadClientCubit(
            RepositoryProvider.of<ClientsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => ReadProductCubit(
            RepositoryProvider.of<ProductsRepository>(ctx),
          )..getAll(),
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
  late final InvoicesViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = InvoicesViewController();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  Future<void> _onCreateInvoice(BuildContext context) async {
    final dto = await showCreateInvoiceDialog(context);
    if (dto == null || !context.mounted) return;
    await context.read<WriteInvoiceCubit>().create(dto);
  }

  @override
  Widget build(BuildContext context) {
    return MultiBlocListener(
      listeners: [
        BlocListener<WriteInvoiceCubit, WriteInvoiceState>(
          listener: (context, state) {
            final messenger = ScaffoldMessenger.of(context);
            switch (state) {
              case InvoiceCreated(:final item):
                messenger.showSnackBar(
                  SnackBar(content: Text('Factura ${item.docNumber} creada')),
                );
              case InvoiceCompleted(:final item):
                messenger.showSnackBar(
                  SnackBar(
                    content: Text('Factura ${item.docNumber} completada'),
                  ),
                );
              case InvoiceCancelled(:final item):
                messenger.showSnackBar(
                  SnackBar(content: Text('Factura ${item.docNumber} anulada')),
                );
              case WriteInvoiceError(:final message):
                messenger.showSnackBar(
                  SnackBar(content: Text('Error: $message')),
                );
              default:
            }
          },
        ),
        BlocListener<
          WriteInvoiceCancellationRequestCubit,
          WriteInvoiceCancellationRequestState
        >(
          listener: (context, state) {
            final messenger = ScaffoldMessenger.of(context);
            switch (state) {
              case InvoiceCancellationRequestCreated(:final item):
                messenger.showSnackBar(
                  SnackBar(
                    content: Text(
                      'Solicitud ${item.docNumber} enviada para ${item.invoiceDocNumber}',
                    ),
                  ),
                );
              case InvoiceCancellationRequestApproved(:final item):
                messenger.showSnackBar(
                  SnackBar(
                    content: Text('Solicitud ${item.docNumber} aprobada'),
                  ),
                );
                context.read<ReadInvoiceCubit>().getAll();
              case InvoiceCancellationRequestRejected(:final item):
                messenger.showSnackBar(
                  SnackBar(
                    content: Text('Solicitud ${item.docNumber} rechazada'),
                  ),
                );
              case WriteInvoiceCancellationRequestError(:final message):
                messenger.showSnackBar(
                  SnackBar(content: Text('Error: $message')),
                );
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
                title: 'Facturación',
                subtitle: 'Gestión de facturas y solicitudes de anulación',
                actions: [
                  IconButton(
                    tooltip: 'Actualizar',
                    onPressed: () {
                      context.read<ReadInvoiceCubit>().getAll();
                      context
                          .read<ReadInvoiceCancellationRequestCubit>()
                          .getAll();
                    },
                    icon: const Icon(Icons.refresh),
                  ),
                  FilledButton.icon(
                    onPressed: () => _onCreateInvoice(context),
                    icon: const Icon(Icons.add),
                    label: const Text('Nueva factura'),
                  ),
                ],
              ),
              Material(
                color: Theme.of(context).colorScheme.surfaceContainerLowest,
                child: const TabBar(
                  tabs: [
                    Tab(text: 'Facturas'),
                    Tab(text: 'Solicitudes de anulación'),
                  ],
                ),
              ),
              Expanded(
                child: TabBarView(
                  children: [
                    _InvoicesTab(viewController: _viewController),
                    _CancellationRequestsTab(viewController: _viewController),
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

class _InvoicesTab extends StatelessWidget {
  const _InvoicesTab({required this.viewController});

  final InvoicesViewController viewController;

  static final NumberFormat _currencyFormat = NumberFormat.currency(
    symbol: r'$',
    decimalDigits: 2,
  );
  static final DateFormat _dateFormat = DateFormat('dd/MM/yyyy HH:mm');

  String _formatCents(int cents) => _currencyFormat.format(cents / 100.0);

  String _formatDate(int millis) {
    if (millis <= 0) return '-';
    return _dateFormat.format(DateTime.fromMillisecondsSinceEpoch(millis));
  }

  Future<void> _onCompleteInvoice(
    BuildContext context,
    InvoiceInDb invoice,
  ) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Completar factura',
      message:
          '¿Deseas completar la factura ${invoice.docNumber} por ${_formatCents(invoice.total)}?',
      confirmLabel: 'Completar',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteInvoiceCubit>().complete(invoice.id);
  }

  Future<void> _onCancelInvoice(
    BuildContext context,
    InvoiceInDb invoice,
  ) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Anular factura',
      message:
          '¿Deseas anular la factura ${invoice.docNumber}? Esta acción revertirá el inventario si aplica.',
      confirmLabel: 'Anular',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteInvoiceCubit>().cancel(invoice.id);
  }

  Future<void> _onRequestCancellation(
    BuildContext context,
    InvoiceInDb invoice,
  ) async {
    final reasonController = TextEditingController();
    final reason = await showDialog<String?>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Solicitar anulación (${invoice.docNumber})'),
        content: TextField(
          controller: reasonController,
          maxLines: 3,
          decoration: const InputDecoration(
            labelText: 'Motivo de anulación *',
            hintText: 'Explica por qué se solicita la anulación',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(null),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () {
              final text = reasonController.text.trim();
              if (text.isEmpty) return;
              Navigator.of(ctx).pop(text);
            },
            child: const Text('Enviar solicitud'),
          ),
        ],
      ),
    );
    reasonController.dispose();

    if (reason == null || reason.isEmpty || !context.mounted) return;
    await context.read<WriteInvoiceCancellationRequestCubit>().create(
      CreateInvoiceCancellationRequest(invoiceId: invoice.id, reason: reason),
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewController,
      builder: (context, _) {
        return BlocBuilder<ReadInvoiceCubit, ReadInvoiceState>(
          builder: (context, state) {
            if (state is ReadInvoiceLoading) {
              return const Center(child: CircularProgressIndicator());
            }
            if (state is ReadInvoiceError) {
              return Padding(
                padding: const EdgeInsets.all(24),
                child: ErrorBanner(
                  message: state.message,
                  onRetry: () => context.read<ReadInvoiceCubit>().getAll(),
                ),
              );
            }

            final allInvoices = switch (state) {
              ReadInvoiceSuccess(:final items) => items,
              _ => const <InvoiceInDb>[],
            };
            final filtered = viewController.filterInvoices(allInvoices);

            final activeInvoices = allInvoices.where(
              (i) => i.status != InvoiceStatus.cancelled,
            );
            final totalAmount = activeInvoices.fold<int>(
              0,
              (sum, i) => sum + i.total,
            );
            final totalPaid = activeInvoices.fold<int>(
              0,
              (sum, i) => sum + i.amountPaid,
            );
            final totalRemaining = activeInvoices.fold<int>(
              0,
              (sum, i) => sum + i.totalRemaining,
            );

            return Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      _TotalCard(
                        label: 'Facturas',
                        value: '${allInvoices.length}',
                        icon: Icons.receipt_long_outlined,
                        color: ColorPalette.primary,
                      ),
                      _TotalCard(
                        label: 'Total facturado',
                        value: _formatCents(totalAmount),
                        icon: Icons.attach_money,
                        color: ColorPalette.success,
                      ),
                      _TotalCard(
                        label: 'Cobrado',
                        value: _formatCents(totalPaid),
                        icon: Icons.payments_outlined,
                        color: ColorPalette.primary,
                      ),
                      _TotalCard(
                        label: 'Pendiente',
                        value: _formatCents(totalRemaining),
                        icon: Icons.pending_actions_outlined,
                        color: ColorPalette.warning,
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      SizedBox(
                        width: 320,
                        child: SearchFieldDebounced(
                          hintText: 'Buscar por número, cliente o nota...',
                          onChanged: viewController.setSearchQuery,
                        ),
                      ),
                      _StatusFilterChips(
                        selectedStatus: viewController.statusFilter,
                        onSelected: viewController.setStatusFilter,
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Expanded(
                    child: filtered.isEmpty
                        ? const EmptyState(
                            icon: Icons.receipt_outlined,
                            title: 'No hay facturas',
                            subtitle:
                                'Crea una nueva factura o ajusta los filtros.',
                          )
                        : ListView.separated(
                            itemCount: filtered.length,
                            separatorBuilder: (_, _) =>
                                const SizedBox(height: 10),
                            itemBuilder: (context, index) {
                              final invoice = filtered[index];
                              final policy = InvoicePolicy(
                                status: invoice.status,
                                financialStatus: invoice.financialStatus,
                                total: invoice.total,
                                amountPaid: invoice.amountPaid,
                                saleItemsCount: invoice.saleItems.length,
                              );
                              final canComplete = policy.canComplete().allowed;
                              final canCancel = policy.canCancel().allowed;
                              final canRequestCancel =
                                  invoice.status == InvoiceStatus.completed &&
                                  (invoice.cancellationRequestId == null ||
                                      invoice.cancellationRequestId!.isEmpty);

                              return Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(16),
                                  child: Row(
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
                                                  invoice.docNumber.isNotEmpty
                                                      ? invoice.docNumber
                                                      : invoice.id,
                                                  style: Theme.of(context)
                                                      .textTheme
                                                      .titleMedium
                                                      ?.copyWith(
                                                        fontWeight:
                                                            FontWeight.w700,
                                                      ),
                                                ),
                                                _invoiceStatusBadge(
                                                  invoice.status,
                                                ),
                                                _financialStatusBadge(
                                                  invoice.financialStatus,
                                                ),
                                              ],
                                            ),
                                            const SizedBox(height: 6),
                                            Text(
                                              '${invoice.clientInfo.fullName} · ${_formatDate(invoice.createdAt)} · ${invoice.saleItems.length} ítem(s)',
                                              style: Theme.of(
                                                context,
                                              ).textTheme.bodyMedium,
                                            ),
                                            if (invoice.description.isNotEmpty)
                                              Padding(
                                                padding: const EdgeInsets.only(
                                                  top: 4,
                                                ),
                                                child: Text(
                                                  invoice.description,
                                                  style: Theme.of(context)
                                                      .textTheme
                                                      .bodySmall
                                                      ?.copyWith(
                                                        color: ColorPalette
                                                            .onSurfaceVariant,
                                                      ),
                                                ),
                                              ),
                                          ],
                                        ),
                                      ),
                                      const SizedBox(width: 16),
                                      Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.end,
                                        children: [
                                          Text(
                                            _formatCents(invoice.total),
                                            style: Theme.of(context)
                                                .textTheme
                                                .titleMedium
                                                ?.copyWith(
                                                  fontWeight: FontWeight.w700,
                                                ),
                                          ),
                                          if (invoice.totalRemaining > 0 &&
                                              invoice.status !=
                                                  InvoiceStatus.cancelled)
                                            Text(
                                              'Saldo: ${_formatCents(invoice.totalRemaining)}',
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .bodySmall
                                                  ?.copyWith(
                                                    color: ColorPalette.warning,
                                                  ),
                                            ),
                                        ],
                                      ),
                                      const SizedBox(width: 12),
                                      Wrap(
                                        spacing: 6,
                                        children: [
                                          if (canComplete)
                                            FilledButton.tonalIcon(
                                              onPressed: () =>
                                                  _onCompleteInvoice(
                                                    context,
                                                    invoice,
                                                  ),
                                              icon: const Icon(
                                                Icons.check_circle_outline,
                                                size: 18,
                                              ),
                                              label: const Text('Completar'),
                                            ),
                                          if (canRequestCancel)
                                            OutlinedButton.icon(
                                              onPressed: () =>
                                                  _onRequestCancellation(
                                                    context,
                                                    invoice,
                                                  ),
                                              icon: const Icon(
                                                Icons.assignment_return_outlined,
                                                size: 18,
                                              ),
                                              label: const Text('Solicitar'),
                                            ),
                                          if (canCancel)
                                            OutlinedButton.icon(
                                              onPressed: () =>
                                                  _onCancelInvoice(
                                                    context,
                                                    invoice,
                                                  ),
                                              icon: const Icon(
                                                Icons.cancel_outlined,
                                                size: 18,
                                              ),
                                              label: const Text('Anular'),
                                            ),
                                        ],
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  StatusBadge _invoiceStatusBadge(String status) {
    return switch (status) {
      InvoiceStatus.completed => const StatusBadge(
        label: 'Completada',
        color: ColorPalette.success,
      ),
      InvoiceStatus.cancelled => const StatusBadge(
        label: 'Anulada',
        color: ColorPalette.error,
      ),
      _ => const StatusBadge(
        label: 'Borrador',
        color: ColorPalette.warning,
      ),
    };
  }

  StatusBadge _financialStatusBadge(String financialStatus) {
    return switch (financialStatus) {
      FinancialStatus.paid => const StatusBadge(
        label: 'Pagada',
        color: ColorPalette.success,
      ),
      FinancialStatus.partiallyPaid => const StatusBadge(
        label: 'Abonada',
        color: ColorPalette.primary,
      ),
      _ => const StatusBadge(
        label: 'Pendiente pago',
        color: ColorPalette.secondary,
      ),
    };
  }
}

class _CancellationRequestsTab extends StatelessWidget {
  const _CancellationRequestsTab({required this.viewController});

  final InvoicesViewController viewController;

  static final NumberFormat _currencyFormat = NumberFormat.currency(
    symbol: r'$',
    decimalDigits: 2,
  );

  String _formatCents(int cents) => _currencyFormat.format(cents / 100.0);

  Future<void> _onApprove(
    BuildContext context,
    InvoiceCancellationRequestInDb request,
  ) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Aprobar solicitud',
      message:
          '¿Deseas aprobar la solicitud ${request.docNumber} para anular la factura ${request.invoiceDocNumber}?',
      confirmLabel: 'Aprobar',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteInvoiceCancellationRequestCubit>().approve(
      request.id,
    );
  }

  Future<void> _onReject(
    BuildContext context,
    InvoiceCancellationRequestInDb request,
  ) async {
    final notesController = TextEditingController();
    final notes = await showDialog<String?>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('Rechazar solicitud (${request.docNumber})'),
        content: TextField(
          controller: notesController,
          maxLines: 3,
          decoration: const InputDecoration(
            labelText: 'Motivo de rechazo *',
            hintText: 'Indica el motivo del rechazo',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(null),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () {
              final text = notesController.text.trim();
              if (text.isEmpty) return;
              Navigator.of(ctx).pop(text);
            },
            child: const Text('Rechazar'),
          ),
        ],
      ),
    );
    notesController.dispose();

    if (notes == null || notes.isEmpty || !context.mounted) return;
    await context.read<WriteInvoiceCancellationRequestCubit>().reject(
      request.id,
      reviewNotes: notes,
    );
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewController,
      builder: (context, _) {
        return BlocBuilder<
          ReadInvoiceCancellationRequestCubit,
          ReadInvoiceCancellationRequestState
        >(
          builder: (context, state) {
            if (state is ReadInvoiceCancellationRequestLoading) {
              return const Center(child: CircularProgressIndicator());
            }
            if (state is ReadInvoiceCancellationRequestError) {
              return Padding(
                padding: const EdgeInsets.all(24),
                child: ErrorBanner(
                  message: state.message,
                  onRetry: () => context
                      .read<ReadInvoiceCancellationRequestCubit>()
                      .getAll(),
                ),
              );
            }

            final requests = switch (state) {
              ReadInvoiceCancellationRequestSuccess(:final items) =>
                viewController.filterCancellationRequests(items),
              _ => const <InvoiceCancellationRequestInDb>[],
            };

            if (requests.isEmpty) {
              return const EmptyState(
                icon: Icons.rule_folder_outlined,
                title: 'Sin solicitudes de anulación',
                subtitle: 'Las solicitudes enviadas aparecerán aquí.',
              );
            }

            return ListView.separated(
              padding: const EdgeInsets.all(24),
              itemCount: requests.length,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final request = requests[index];
                return Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Wrap(
                                spacing: 8,
                                runSpacing: 6,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  Text(
                                    '${request.docNumber} · ${request.invoiceDocNumber}',
                                    style: Theme.of(context)
                                        .textTheme
                                        .titleMedium
                                        ?.copyWith(fontWeight: FontWeight.w700),
                                  ),
                                  _requestStatusBadge(request.status),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Text(
                                'Cliente: ${request.clientInfo.fullName} · Total: ${_formatCents(request.invoiceTotal)}',
                                style: Theme.of(context).textTheme.bodyMedium,
                              ),
                              const SizedBox(height: 4),
                              Text(
                                'Motivo: ${request.reason}',
                                style: Theme.of(context).textTheme.bodySmall
                                    ?.copyWith(
                                      color: ColorPalette.onSurfaceVariant,
                                    ),
                              ),
                              if (request.reviewNotes != null &&
                                  request.reviewNotes!.isNotEmpty)
                                Padding(
                                  padding: const EdgeInsets.only(top: 2),
                                  child: Text(
                                    'Revisión: ${request.reviewNotes}',
                                    style: Theme.of(
                                      context,
                                    ).textTheme.bodySmall,
                                  ),
                                ),
                            ],
                          ),
                        ),
                        if (request.isPending) ...[
                          const SizedBox(width: 12),
                          Wrap(
                            spacing: 8,
                            children: [
                              FilledButton.tonalIcon(
                                onPressed: () => _onApprove(context, request),
                                icon: const Icon(Icons.check, size: 18),
                                label: const Text('Aprobar'),
                              ),
                              OutlinedButton.icon(
                                onPressed: () => _onReject(context, request),
                                icon: const Icon(Icons.close, size: 18),
                                label: const Text('Rechazar'),
                              ),
                            ],
                          ),
                        ],
                      ],
                    ),
                  ),
                );
              },
            );
          },
        );
      },
    );
  }

  StatusBadge _requestStatusBadge(String status) {
    return switch (status) {
      CancellationRequestStatus.approved => const StatusBadge(
        label: 'Aprobada',
        color: ColorPalette.success,
      ),
      CancellationRequestStatus.rejected => const StatusBadge(
        label: 'Rechazada',
        color: ColorPalette.error,
      ),
      CancellationRequestStatus.cancelled => const StatusBadge(
        label: 'Cancelada',
        color: ColorPalette.secondary,
      ),
      _ => const StatusBadge(
        label: 'Pendiente',
        color: ColorPalette.warning,
      ),
    };
  }
}

class _StatusFilterChips extends StatelessWidget {
  const _StatusFilterChips({
    required this.selectedStatus,
    required this.onSelected,
  });

  final String? selectedStatus;
  final ValueChanged<String?> onSelected;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      children: [
        ChoiceChip(
          label: const Text('Todas'),
          selected: selectedStatus == null,
          onSelected: (_) => onSelected(null),
        ),
        ChoiceChip(
          label: const Text('Borrador'),
          selected: selectedStatus == InvoiceStatus.draft,
          onSelected: (_) => onSelected(InvoiceStatus.draft),
        ),
        ChoiceChip(
          label: const Text('Completada'),
          selected: selectedStatus == InvoiceStatus.completed,
          onSelected: (_) => onSelected(InvoiceStatus.completed),
        ),
        ChoiceChip(
          label: const Text('Anulada'),
          selected: selectedStatus == InvoiceStatus.cancelled,
          onSelected: (_) => onSelected(InvoiceStatus.cancelled),
        ),
      ],
    );
  }
}

class _TotalCard extends StatelessWidget {
  const _TotalCard({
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
    final theme = Theme.of(context);
    return SizedBox(
      width: 210,
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              CircleAvatar(
                backgroundColor: color.withAlpha(24),
                foregroundColor: color,
                child: Icon(icon, size: 20),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      label,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: ColorPalette.onSurfaceVariant,
                      ),
                    ),
                    Text(
                      value,
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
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
