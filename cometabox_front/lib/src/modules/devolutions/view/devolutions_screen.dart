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
import '../controllers/devolutions_view_controller.dart';
import '../dialogs/create_devolution_dialog.dart';

class DevolutionsScreen extends StatelessWidget {
  const DevolutionsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadDevolutionCubit(
            RepositoryProvider.of<DevolutionsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteDevolutionCubit(
            RepositoryProvider.of<DevolutionsRepository>(ctx),
          ),
        ),
        BlocProvider(
          create: (ctx) => ReadInvoiceCubit(
            RepositoryProvider.of<InvoicesRepository>(ctx),
          )..getAll(
            params: const InvoiceQueryParams(status: InvoiceStatus.completed),
          ),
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
  late final DevolutionsViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = DevolutionsViewController();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  Future<void> _onCreateDevolution(BuildContext context) async {
    final dto = await showCreateDevolutionDialog(context);
    if (dto == null || !context.mounted) return;
    await context.read<WriteDevolutionCubit>().create(dto);
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteDevolutionCubit, WriteDevolutionState>(
      listener: (context, state) {
        final messenger = ScaffoldMessenger.of(context);
        switch (state) {
          case DevolutionCreated(:final item):
            messenger.showSnackBar(
              SnackBar(content: Text('Devolución ${item.docNumber} creada')),
            );
          case DevolutionCompleted(:final item):
            messenger.showSnackBar(
              SnackBar(
                content: Text('Devolución ${item.docNumber} completada'),
              ),
            );
          case DevolutionCancelled(:final item):
            messenger.showSnackBar(
              SnackBar(content: Text('Devolución ${item.docNumber} anulada')),
            );
          case WriteDevolutionError(:final message):
            messenger.showSnackBar(
              SnackBar(content: Text('Error: $message')),
            );
          default:
        }
      },
      child: Scaffold(
        body: Column(
          children: [
            PageHeader(
              title: 'Devoluciones',
              subtitle: 'Control de devoluciones sobre facturas completadas',
              actions: [
                IconButton(
                  tooltip: 'Actualizar',
                  onPressed: () {
                    context.read<ReadDevolutionCubit>().getAll();
                    context.read<ReadInvoiceCubit>().getAll(
                      params: const InvoiceQueryParams(
                        status: InvoiceStatus.completed,
                      ),
                    );
                  },
                  icon: const Icon(Icons.refresh),
                ),
                FilledButton.icon(
                  onPressed: () => _onCreateDevolution(context),
                  icon: const Icon(Icons.add),
                  label: const Text('Nueva devolución'),
                ),
              ],
            ),
            Expanded(
              child: _Body(viewController: _viewController),
            ),
          ],
        ),
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({required this.viewController});

  final DevolutionsViewController viewController;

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

  Future<void> _onComplete(
    BuildContext context,
    DevolutionInDb devolution,
  ) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Completar devolución',
      message:
          '¿Deseas completar la devolución ${devolution.docNumber}? El stock de los ítems será reingresado.',
      confirmLabel: 'Completar',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteDevolutionCubit>().complete(devolution.id);
  }

  Future<void> _onCancel(
    BuildContext context,
    DevolutionInDb devolution,
  ) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Anular devolución',
      message:
          '¿Deseas anular la devolución ${devolution.docNumber}?',
      confirmLabel: 'Anular',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteDevolutionCubit>().cancel(devolution.id);
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewController,
      builder: (context, _) {
        return BlocBuilder<ReadDevolutionCubit, ReadDevolutionState>(
          builder: (context, state) {
            if (state is ReadDevolutionLoading) {
              return const Center(child: CircularProgressIndicator());
            }
            if (state is ReadDevolutionError) {
              return Padding(
                padding: const EdgeInsets.all(24),
                child: ErrorBanner(
                  message: state.message,
                  onRetry: () => context.read<ReadDevolutionCubit>().getAll(),
                ),
              );
            }

            final allDevolutions = switch (state) {
              ReadDevolutionSuccess(:final items) => items,
              _ => const <DevolutionInDb>[],
            };
            final filtered = viewController.filterDevolutions(allDevolutions);

            return Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      SizedBox(
                        width: 320,
                        child: SearchFieldDebounced(
                          hintText:
                              'Buscar por número, factura o cliente...',
                          onChanged: viewController.setSearchQuery,
                        ),
                      ),
                      Wrap(
                        spacing: 8,
                        children: [
                          ChoiceChip(
                            label: const Text('Todas'),
                            selected: viewController.statusFilter == null,
                            onSelected: (_) =>
                                viewController.setStatusFilter(null),
                          ),
                          ChoiceChip(
                            label: const Text('Pendiente'),
                            selected:
                                viewController.statusFilter ==
                                DevolutionStatus.pending,
                            onSelected: (_) => viewController.setStatusFilter(
                              DevolutionStatus.pending,
                            ),
                          ),
                          ChoiceChip(
                            label: const Text('Completada'),
                            selected:
                                viewController.statusFilter ==
                                DevolutionStatus.completed,
                            onSelected: (_) => viewController.setStatusFilter(
                              DevolutionStatus.completed,
                            ),
                          ),
                          ChoiceChip(
                            label: const Text('Anulada'),
                            selected:
                                viewController.statusFilter ==
                                DevolutionStatus.cancelled,
                            onSelected: (_) => viewController.setStatusFilter(
                              DevolutionStatus.cancelled,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Expanded(
                    child: filtered.isEmpty
                        ? const EmptyState(
                            icon: Icons.assignment_return_outlined,
                            title: 'No hay devoluciones',
                            subtitle:
                                'Registra una nueva devolución o ajusta los filtros.',
                          )
                        : ListView.separated(
                            itemCount: filtered.length,
                            separatorBuilder: (_, _) =>
                                const SizedBox(height: 10),
                            itemBuilder: (context, index) {
                              final devolution = filtered[index];
                              final policy = DevolutionPolicy(
                                status: devolution.status,
                              );
                              final canComplete = policy.canComplete().allowed;
                              final canCancel = policy.canCancel().allowed;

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
                                                  devolution.docNumber.isNotEmpty
                                                      ? devolution.docNumber
                                                      : devolution.id,
                                                  style: Theme.of(context)
                                                      .textTheme
                                                      .titleMedium
                                                      ?.copyWith(
                                                        fontWeight:
                                                            FontWeight.w700,
                                                      ),
                                                ),
                                                _devolutionStatusBadge(
                                                  devolution.status,
                                                ),
                                              ],
                                            ),
                                            const SizedBox(height: 6),
                                            Text(
                                              'Factura: ${devolution.originalInvoiceDocNumber.isNotEmpty ? devolution.originalInvoiceDocNumber : devolution.originalInvoiceId} · ${devolution.clientInfo.fullName} · ${_formatDate(devolution.createdAt)}',
                                              style: Theme.of(
                                                context,
                                              ).textTheme.bodyMedium,
                                            ),
                                            if (devolution.description.isNotEmpty)
                                              Padding(
                                                padding: const EdgeInsets.only(
                                                  top: 4,
                                                ),
                                                child: Text(
                                                  devolution.description,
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
                                            _formatCents(devolution.total),
                                            style: Theme.of(context)
                                                .textTheme
                                                .titleMedium
                                                ?.copyWith(
                                                  fontWeight: FontWeight.w700,
                                                ),
                                          ),
                                          Text(
                                            '${devolution.returnedItems.length} ítem(s)',
                                            style: Theme.of(
                                              context,
                                            ).textTheme.bodySmall,
                                          ),
                                        ],
                                      ),
                                      const SizedBox(width: 12),
                                      Wrap(
                                        spacing: 6,
                                        children: [
                                          if (canComplete)
                                            FilledButton.tonalIcon(
                                              onPressed: () => _onComplete(
                                                context,
                                                devolution,
                                              ),
                                              icon: const Icon(
                                                Icons.check_circle_outline,
                                                size: 18,
                                              ),
                                              label: const Text('Completar'),
                                            ),
                                          if (canCancel)
                                            OutlinedButton.icon(
                                              onPressed: () => _onCancel(
                                                context,
                                                devolution,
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

  StatusBadge _devolutionStatusBadge(String status) {
    return switch (status) {
      DevolutionStatus.completed => const StatusBadge(
        label: 'Completada',
        color: ColorPalette.success,
      ),
      DevolutionStatus.cancelled => const StatusBadge(
        label: 'Anulada',
        color: ColorPalette.error,
      ),
      _ => const StatusBadge(
        label: 'Pendiente',
        color: ColorPalette.warning,
      ),
    };
  }
}
