import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/app_theme.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/status_badge.dart';

class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final nowMs = DateTime.now().millisecondsSinceEpoch;
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadAppointmentCubit(
            ctx.read<AppointmentsRepository>(),
          )..getAll(
              params: AppointmentQueryParams(
                startFrom: nowMs,
                limit: 20,
              ),
            ),
        ),
        BlocProvider(
          create: (ctx) => ReadAppointmentRequestCubit(
            ctx.read<AppointmentRequestsRepository>(),
          )..getAll(
              params: const AppointmentRequestQueryParams(
                status: AppointmentRequestStatus.pending,
                limit: 50,
              ),
            ),
        ),
        BlocProvider(
          create: (ctx) => ReadInvoiceCubit(
            ctx.read<InvoicesRepository>(),
          )..getAll(
              params: const InvoiceQueryParams(
                excludeCancelled: true,
                limit: 50,
              ),
            ),
        ),
        BlocProvider(
          create: (ctx) => ReadCashMovementCubit(
            ctx.read<CashMovementsRepository>(),
          )..getTotals(),
        ),
      ],
      child: const _RootScaffold(),
    );
  }
}

class _RootScaffold extends StatelessWidget {
  const _RootScaffold();

  void _refreshAll(BuildContext context) {
    final nowMs = DateTime.now().millisecondsSinceEpoch;
    context.read<ReadAppointmentCubit>().getAll(
      params: AppointmentQueryParams(startFrom: nowMs, limit: 20),
    );
    context.read<ReadAppointmentRequestCubit>().getAll(
      params: const AppointmentRequestQueryParams(
        status: AppointmentRequestStatus.pending,
        limit: 50,
      ),
    );
    context.read<ReadInvoiceCubit>().getAll(
      params: const InvoiceQueryParams(excludeCancelled: true, limit: 50),
    );
    context.read<ReadCashMovementCubit>().getTotals();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Column(
        children: [
          PageHeader(
            title: 'Inicio',
            subtitle: 'Resumen de citas, solicitudes, ventas y caja',
            actions: [
              OutlinedButton.icon(
                onPressed: () => _refreshAll(context),
                icon: const Icon(Icons.refresh, size: 18),
                label: const Text('Actualizar'),
              ),
            ],
          ),
          const Expanded(child: _Body()),
        ],
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body();

  String _formatCents(int cents) {
    final formatter = NumberFormat.currency(symbol: '\$', decimalDigits: 2);
    return formatter.format(cents / 100.0);
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final crossAxisCount = width >= 1050
                  ? 4
                  : width >= 620
                  ? 2
                  : 1;
              final itemWidth =
                  (width - (16 * (crossAxisCount - 1))) / crossAxisCount;

              return Wrap(
                spacing: 16,
                runSpacing: 16,
                children: [
                  SizedBox(
                    width: itemWidth,
                    child:
                        BlocBuilder<ReadAppointmentCubit, ReadAppointmentState>(
                          builder: (context, state) {
                            final value = switch (state) {
                              ReadAppointmentSuccess(:final items) =>
                                '${items.length}',
                              ReadAppointmentLoading() => '...',
                              ReadAppointmentError() => 'Error',
                              _ => '0',
                            };
                            return _KpiCard(
                              title: 'Próximas citas',
                              value: value,
                              icon: Icons.calendar_month_outlined,
                              color: ColorPalette.primary,
                            );
                          },
                        ),
                  ),
                  SizedBox(
                    width: itemWidth,
                    child:
                        BlocBuilder<
                          ReadAppointmentRequestCubit,
                          ReadAppointmentRequestState
                        >(
                          builder: (context, state) {
                            final value = switch (state) {
                              ReadAppointmentRequestSuccess(:final items) =>
                                '${items.length}',
                              ReadAppointmentRequestLoading() => '...',
                              ReadAppointmentRequestError() => 'Error',
                              _ => '0',
                            };
                            return _KpiCard(
                              title: 'Solicitudes pendientes',
                              value: value,
                              icon: Icons.mark_email_unread_outlined,
                              color: ColorPalette.warning,
                            );
                          },
                        ),
                  ),
                  SizedBox(
                    width: itemWidth,
                    child: BlocBuilder<ReadInvoiceCubit, ReadInvoiceState>(
                      builder: (context, state) {
                        final value = switch (state) {
                          ReadInvoiceSuccess(:final items) => _formatCents(
                            items.fold<int>(0, (sum, inv) => sum + inv.total),
                          ),
                          ReadInvoiceLoading() => '...',
                          ReadInvoiceError() => 'Error',
                          _ => _formatCents(0),
                        };
                        return _KpiCard(
                          title: 'Facturación reciente',
                          value: value,
                          icon: Icons.receipt_long_outlined,
                          color: ColorPalette.success,
                        );
                      },
                    ),
                  ),
                  SizedBox(
                    width: itemWidth,
                    child:
                        BlocBuilder<
                          ReadCashMovementCubit,
                          ReadCashMovementState
                        >(
                          builder: (context, state) {
                            final value = switch (state) {
                              ReadCashMovementSuccess(:final totals) =>
                                _formatCents(totals?.netBalance ?? 0),
                              ReadCashMovementLoading() => '...',
                              ReadCashMovementError() => 'Error',
                              _ => _formatCents(0),
                            };
                            return _KpiCard(
                              title: 'Balance neto de caja',
                              value: value,
                              icon: Icons.point_of_sale_outlined,
                              color: ColorPalette.deepNavy,
                            );
                          },
                        ),
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 24),
          const _UpcomingAppointmentsCard(),
        ],
      ),
    );
  }
}

class _KpiCard extends StatelessWidget {
  const _KpiCard({
    required this.title,
    required this.value,
    required this.icon,
    required this.color,
  });

  final String title;
  final String value;
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: color.withAlpha(24),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: color),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    value,
                    style: theme.textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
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

class _UpcomingAppointmentsCard extends StatelessWidget {
  const _UpcomingAppointmentsCard();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final dateFormat = DateFormat('dd/MM/yyyy HH:mm');

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Próximas citas',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 14),
            BlocBuilder<ReadAppointmentCubit, ReadAppointmentState>(
              builder: (context, state) {
                return switch (state) {
                  ReadAppointmentLoading() => const Padding(
                    padding: EdgeInsets.symmetric(vertical: 32),
                    child: Center(child: CircularProgressIndicator()),
                  ),
                  ReadAppointmentError(:final message) => ErrorBanner(
                    message: message,
                    onRetry: () =>
                        context.read<ReadAppointmentCubit>().getAll(
                          params: AppointmentQueryParams(
                            startFrom: DateTime.now().millisecondsSinceEpoch,
                            limit: 20,
                          ),
                        ),
                  ),
                  ReadAppointmentSuccess(:final items) when items.isEmpty =>
                    const EmptyState(
                      icon: Icons.event_busy_outlined,
                      title: 'Sin próximas citas',
                      subtitle:
                          'No hay citas programadas a partir de este momento.',
                    ),
                  ReadAppointmentSuccess(:final items) => ListView.separated(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemCount: items.length > 8 ? 8 : items.length,
                    separatorBuilder: (_, _) => const Divider(height: 16),
                    itemBuilder: (context, index) {
                      final appointment = items[index];
                      final startDate = DateTime.fromMillisecondsSinceEpoch(
                        appointment.startAt,
                      );
                      return Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  appointment.clientName,
                                  style: theme.textTheme.bodyMedium?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  '${dateFormat.format(startDate)} · ${appointment.reason}',
                                  style: theme.textTheme.bodySmall?.copyWith(
                                    color: theme.colorScheme.onSurfaceVariant,
                                  ),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 12),
                          _AppointmentStatusBadge(status: appointment.status),
                        ],
                      );
                    },
                  ),
                  _ => const SizedBox.shrink(),
                };
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _AppointmentStatusBadge extends StatelessWidget {
  const _AppointmentStatusBadge({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final (label, color) = switch (status) {
      AppointmentStatus.confirmed => ('Confirmada', ColorPalette.success),
      AppointmentStatus.completed => ('Completada', ColorPalette.primary),
      AppointmentStatus.cancelled => ('Cancelada', ColorPalette.error),
      AppointmentStatus.noShow => ('No asistió', ColorPalette.warning),
      _ => ('Programada', ColorPalette.secondary),
    };
    return StatusBadge(label: label, color: color);
  }
}
