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
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/cash_movements_view_controller.dart';
import '../dialogs/cash_movement_editor_dialog.dart';

class CashMovementsScreen extends StatelessWidget {
  const CashMovementsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider<ReadCashMovementCubit>(
          create: (ctx) =>
              ReadCashMovementCubit(ctx.read<CashMovementsRepository>()),
        ),
        BlocProvider<WriteCashMovementCubit>(
          create: (ctx) =>
              WriteCashMovementCubit(ctx.read<CashMovementsRepository>()),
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
  late final CashMovementsViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = CashMovementsViewController();
    _loadData();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    final readCubit = context.read<ReadCashMovementCubit>();
    final typeParam = _viewController.typeFilter?.apiValue;
    final params = typeParam != null
        ? CashMovementQueryParams(type: typeParam)
        : null;

    await readCubit.getAll(params: params);
    if (!mounted) return;
    await readCubit.getTotals(params: params);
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

  String _formatCents(int cents) => '\$${(cents / 100).toStringAsFixed(2)}';

  String _formatDate(int millis) {
    if (millis <= 0) return '-';
    return DateFormat(
      'dd/MM/yyyy HH:mm',
    ).format(DateTime.fromMillisecondsSinceEpoch(millis));
  }

  Future<void> _openEditor({CashMovementInDb? initial}) async {
    final saved = await showCashMovementEditorDialog(
      context,
      initial: initial,
    );
    if (saved == true && mounted) {
      await _loadData();
    }
  }

  Future<void> _confirmDelete(CashMovementInDb movement) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar movimiento ${movement.docNumber}',
      message:
          '¿Seguro que deseas eliminar el movimiento "${movement.reason}" por ${_formatCents(movement.amount)}?',
      confirmLabel: 'Eliminar',
    );
    if (!confirmed || !mounted) return;
    await context.read<WriteCashMovementCubit>().delete(movement.id);
  }

  @override
  Widget build(BuildContext context) {
    final sessionState = getIt.isRegistered<AppSessionCubit>()
        ? getIt<AppSessionCubit>().state
        : null;
    final currentUser = sessionState?.currentUser;

    return BlocListener<WriteCashMovementCubit, WriteCashMovementState>(
      listener: (context, state) {
        switch (state) {
          case CashMovementCreated(:final item):
            _showSnackBar('Movimiento ${item.docNumber} registrado');
            _loadData();
          case CashMovementUpdated(:final item):
            _showSnackBar('Movimiento ${item.docNumber} actualizado');
          case CashMovementDeleted(:final item):
            _showSnackBar('Movimiento ${item.docNumber} eliminado');
            _loadData();
          case WriteCashMovementError(:final message):
            _showSnackBar(message, isError: true);
          default:
        }
      },
      child: Scaffold(
        body: Column(
          children: [
            PageHeader(
              title: 'Movimientos de Caja',
              subtitle: 'Control de entradas, salidas y balance neto de caja',
              actions: [
                OutlinedButton.icon(
                  onPressed: _loadData,
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('Actualizar'),
                ),
                FilledButton.icon(
                  onPressed: () => _openEditor(),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Nuevo movimiento'),
                ),
              ],
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    BlocBuilder<ReadCashMovementCubit, ReadCashMovementState>(
                      builder: (context, state) {
                        final totals = state is ReadCashMovementSuccess
                            ? state.totals ?? const CashMovementTotals()
                            : const CashMovementTotals();

                        return Row(
                          children: [
                            Expanded(
                              child: _TotalsCard(
                                label: 'Entradas (${totals.countIn})',
                                value: _formatCents(totals.totalIn),
                                icon: Icons.arrow_downward,
                                color: ColorPalette.success,
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: _TotalsCard(
                                label: 'Salidas (${totals.countOut})',
                                value: _formatCents(totals.totalOut),
                                icon: Icons.arrow_upward,
                                color: ColorPalette.error,
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: _TotalsCard(
                                label: 'Balance neto',
                                value: _formatCents(totals.netBalance),
                                icon: Icons.account_balance_wallet_outlined,
                                color: ColorPalette.primary,
                              ),
                            ),
                          ],
                        );
                      },
                    ),
                    const SizedBox(height: 16),
                    ListenableBuilder(
                      listenable: _viewController,
                      builder: (context, _) {
                        return Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            ChoiceChip(
                              label: const Text('Todos'),
                              selected: _viewController.typeFilter == null,
                              onSelected: (_) {
                                _viewController.setTypeFilter(null);
                                _loadData();
                              },
                            ),
                            ChoiceChip(
                              label: const Text('Entradas'),
                              selected:
                                  _viewController.typeFilter ==
                                  CashMovementType.cashIn,
                              onSelected: (_) {
                                _viewController.setTypeFilter(
                                  CashMovementType.cashIn,
                                );
                                _loadData();
                              },
                            ),
                            ChoiceChip(
                              label: const Text('Salidas'),
                              selected:
                                  _viewController.typeFilter ==
                                  CashMovementType.cashOut,
                              onSelected: (_) {
                                _viewController.setTypeFilter(
                                  CashMovementType.cashOut,
                                );
                                _loadData();
                              },
                            ),
                          ],
                        );
                      },
                    ),
                    const SizedBox(height: 16),
                    Expanded(
                      child:
                          BlocBuilder<
                            ReadCashMovementCubit,
                            ReadCashMovementState
                          >(
                            builder: (context, state) {
                              if (state is ReadCashMovementLoading) {
                                return const Center(
                                  child: CircularProgressIndicator(),
                                );
                              }
                              if (state is ReadCashMovementError) {
                                return Center(
                                  child: ErrorBanner(
                                    message: state.message,
                                    onRetry: _loadData,
                                  ),
                                );
                              }

                              final items = state is ReadCashMovementSuccess
                                  ? state.items
                                  : const <CashMovementInDb>[];

                              return ListenableBuilder(
                                listenable: _viewController,
                                builder: (context, _) {
                                  final filtered = _viewController
                                      .filterMovements(items);
                                  if (filtered.isEmpty) {
                                    return const EmptyState(
                                      icon: Icons.point_of_sale_outlined,
                                      title: 'Sin movimientos de caja',
                                      subtitle:
                                          'Registra una entrada o salida de efectivo para verla aquí.',
                                    );
                                  }

                                  return RefreshIndicator(
                                    onRefresh: _loadData,
                                    child: ListView.separated(
                                      itemCount: filtered.length,
                                      separatorBuilder: (_, _) =>
                                          const SizedBox(height: 10),
                                      itemBuilder: (context, index) {
                                        final movement = filtered[index];
                                        final isCashIn =
                                            movement.type ==
                                            CashMovementType.cashIn;
                                        final canModify = currentUser == null
                                            ? true
                                            : CashMovementPolicy.canModifyOrDelete(
                                                authUserId: currentUser.id,
                                                authUserRole: currentUser.role,
                                                createdById:
                                                    movement.createdBy.id,
                                              ).allowed;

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
                                                        CrossAxisAlignment
                                                            .start,
                                                    children: [
                                                      Wrap(
                                                        spacing: 8,
                                                        runSpacing: 6,
                                                        crossAxisAlignment:
                                                            WrapCrossAlignment
                                                                .center,
                                                        children: [
                                                          Text(
                                                            movement
                                                                    .docNumber
                                                                    .isNotEmpty
                                                                ? movement
                                                                      .docNumber
                                                                : movement.id,
                                                            style:
                                                                Theme.of(
                                                                      context,
                                                                    )
                                                                    .textTheme
                                                                    .titleMedium
                                                                    ?.copyWith(
                                                                      fontWeight:
                                                                          FontWeight
                                                                              .w700,
                                                                    ),
                                                          ),
                                                          StatusBadge(
                                                            label: isCashIn
                                                                ? 'Entrada'
                                                                : 'Salida',
                                                            color: isCashIn
                                                                ? ColorPalette
                                                                      .success
                                                                : ColorPalette
                                                                      .error,
                                                          ),
                                                        ],
                                                      ),
                                                      const SizedBox(height: 6),
                                                      Text(
                                                        movement.reason,
                                                        style: Theme.of(
                                                          context,
                                                        ).textTheme.bodyMedium,
                                                      ),
                                                      const SizedBox(height: 4),
                                                      Text(
                                                        'Por ${movement.createdBy.fullName.isNotEmpty ? movement.createdBy.fullName : movement.createdBy.username} · ${_formatDate(movement.createdAt)}',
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
                                                  crossAxisAlignment:
                                                      CrossAxisAlignment.end,
                                                  children: [
                                                    Text(
                                                      '${isCashIn ? '+' : '-'}${_formatCents(movement.amount)}',
                                                      style: Theme.of(context)
                                                          .textTheme
                                                          .titleMedium
                                                          ?.copyWith(
                                                            fontWeight:
                                                                FontWeight.w700,
                                                            color: isCashIn
                                                                ? ColorPalette
                                                                      .success
                                                                : ColorPalette
                                                                      .error,
                                                          ),
                                                    ),
                                                    if (canModify) ...[
                                                      const SizedBox(height: 6),
                                                      Row(
                                                        mainAxisSize:
                                                            MainAxisSize.min,
                                                        children: [
                                                          IconButton(
                                                            tooltip:
                                                                'Editar razón',
                                                            onPressed: () =>
                                                                _openEditor(
                                                                  initial:
                                                                      movement,
                                                                ),
                                                            icon: const Icon(
                                                              Icons
                                                                  .edit_outlined,
                                                              size: 18,
                                                            ),
                                                          ),
                                                          IconButton(
                                                            tooltip: 'Eliminar',
                                                            onPressed: () =>
                                                                _confirmDelete(
                                                                  movement,
                                                                ),
                                                            icon: const Icon(
                                                              Icons
                                                                  .delete_outline,
                                                              size: 18,
                                                              color:
                                                                  ColorPalette
                                                                      .error,
                                                            ),
                                                          ),
                                                        ],
                                                      ),
                                                    ],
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
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TotalsCard extends StatelessWidget {
  const _TotalsCard({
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
