import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../controllers/appointment_requests_view_controller.dart';

class AppointmentRequestsScreen extends StatelessWidget {
  const AppointmentRequestsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadAppointmentRequestCubit(
            RepositoryProvider.of<AppointmentRequestsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteAppointmentRequestCubit(
            RepositoryProvider.of<AppointmentRequestsRepository>(ctx),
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
  late final AppointmentRequestsViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AppointmentRequestsViewController();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _reload() {
    context.read<ReadAppointmentRequestCubit>().getAll(
      params: _controller.toQueryParams(),
    );
  }

  Future<void> _approveRequest(AppointmentRequestInDb request) async {
    final approvedPayload = await _showApproveDialog(context, request);
    if (approvedPayload == null || !mounted) return;
    context.read<WriteAppointmentRequestCubit>().approve(
      request.id,
      approvedPayload,
    );
  }

  Future<void> _rejectRequest(AppointmentRequestInDb request) async {
    final reason = await _showRejectDialog(context, request);
    if (reason == null || !mounted) return;
    context.read<WriteAppointmentRequestCubit>().reject(request.id, reason);
  }

  Future<ApproveAppointmentRequest?> _showApproveDialog(
    BuildContext context,
    AppointmentRequestInDb request,
  ) async {
    final initialStart = request.preferredStartAt != null
        ? DateTime.fromMillisecondsSinceEpoch(request.preferredStartAt!)
        : DateTime.now().add(const Duration(hours: 1));
    DateTime selectedDate = DateTime(
      initialStart.year,
      initialStart.month,
      initialStart.day,
    );
    TimeOfDay startTime = TimeOfDay(
      hour: initialStart.hour,
      minute: initialStart.minute,
    );
    TimeOfDay endTime = TimeOfDay(
      hour: (initialStart.hour + 1) % 24,
      minute: initialStart.minute,
    );
    final dateFmt = DateFormat('dd/MM/yyyy');

    return showDialog<ApproveAppointmentRequest>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          final startDt = DateTime(
            selectedDate.year,
            selectedDate.month,
            selectedDate.day,
            startTime.hour,
            startTime.minute,
          );
          final endDt = DateTime(
            selectedDate.year,
            selectedDate.month,
            selectedDate.day,
            endTime.hour,
            endTime.minute,
          );
          final isValid = endDt.isAfter(startDt);

          return AlertDialog(
            title: const Text('Aprobar solicitud'),
            content: SizedBox(
              width: 420,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    'Se creará una cita para ${request.requesterName} (${request.phone}).',
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        flex: 2,
                        child: OutlinedButton.icon(
                          onPressed: () async {
                            final picked = await showDatePicker(
                              context: ctx,
                              initialDate: selectedDate,
                              firstDate: DateTime(2020),
                              lastDate: DateTime(2035),
                            );
                            if (picked != null) {
                              setDialogState(() => selectedDate = picked);
                            }
                          },
                          icon: const Icon(
                            Icons.calendar_today_outlined,
                            size: 16,
                          ),
                          label: Text(dateFmt.format(selectedDate)),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () async {
                            final picked = await showTimePicker(
                              context: ctx,
                              initialTime: startTime,
                            );
                            if (picked != null) {
                              setDialogState(() => startTime = picked);
                            }
                          },
                          child: Text(startTime.format(ctx)),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () async {
                            final picked = await showTimePicker(
                              context: ctx,
                              initialTime: endTime,
                            );
                            if (picked != null) {
                              setDialogState(() => endTime = picked);
                            }
                          },
                          child: Text(endTime.format(ctx)),
                        ),
                      ),
                    ],
                  ),
                  if (!isValid) ...[
                    const SizedBox(height: 8),
                    Text(
                      'La hora de fin debe ser posterior a la hora de inicio.',
                      style: TextStyle(
                        color: Theme.of(ctx).colorScheme.error,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(),
                child: const Text('Cancelar'),
              ),
              FilledButton(
                onPressed: !isValid
                    ? null
                    : () {
                        final session = getIt<AppSessionCubit>().state;
                        Navigator.of(ctx).pop(
                          ApproveAppointmentRequest(
                            assignedUserId: session.currentUser?.id ?? '',
                            startAt: startDt.millisecondsSinceEpoch,
                            endAt: endDt.millisecondsSinceEpoch,
                            branchId: session.currentBranchId,
                          ),
                        );
                      },
                child: const Text('Aprobar'),
              ),
            ],
          );
        },
      ),
    );
  }

  Future<String?> _showRejectDialog(
    BuildContext context,
    AppointmentRequestInDb request,
  ) async {
    final formKey = GlobalKey<FormState>();
    final reasonController = TextEditingController();
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Rechazar solicitud'),
        content: SizedBox(
          width: 400,
          child: Form(
            key: formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text('Indica el motivo de rechazo para ${request.requesterName}.'),
                const SizedBox(height: 12),
                TextFormField(
                  controller: reasonController,
                  maxLines: 3,
                  decoration: const InputDecoration(
                    labelText: 'Motivo de rechazo *',
                  ),
                  validator: (v) => (v == null || v.trim().isEmpty)
                      ? 'Ingresa un motivo de rechazo'
                      : null,
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(ctx).colorScheme.error,
            ),
            onPressed: () {
              if (!formKey.currentState!.validate()) return;
              Navigator.of(ctx).pop(reasonController.text.trim());
            },
            child: const Text('Rechazar'),
          ),
        ],
      ),
    );
    reasonController.dispose();
    return result;
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteAppointmentRequestCubit,
        WriteAppointmentRequestState>(
      listener: (context, state) {
        switch (state) {
          case AppointmentRequestApproved(:final result):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  'Solicitud aprobada para ${result.client.fullName}',
                ),
              ),
            );
          case AppointmentRequestRejected(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Solicitud de ${item.requesterName} rechazada'),
              ),
            );
          case AppointmentRequestDeleted(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Solicitud de ${item.requesterName} eliminada'),
              ),
            );
          case WriteAppointmentRequestError(:final message):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Error: $message')),
            );
          default:
        }
      },
      child: Scaffold(
        body: Column(
          children: [
            PageHeader(
              title: 'Solicitudes de Cita',
              subtitle: 'Revisión y aprobación de solicitudes entrantes',
              actions: [
                OutlinedButton.icon(
                  onPressed: _reload,
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('Actualizar'),
                ),
              ],
            ),
            _FiltersBar(
              controller: _controller,
              onFilterChanged: _reload,
            ),
            Expanded(
              child: _Body(
                onRetry: _reload,
                onApprove: _approveRequest,
                onReject: _rejectRequest,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _FiltersBar extends StatelessWidget {
  const _FiltersBar({
    required this.controller,
    required this.onFilterChanged,
  });

  final AppointmentRequestsViewController controller;
  final VoidCallback onFilterChanged;

  static const _statusOptions = <(String?, String)>[
    (null, 'Todas'),
    (AppointmentRequestStatus.pending, 'Pendientes'),
    (AppointmentRequestStatus.approved, 'Aprobadas'),
    (AppointmentRequestStatus.rejected, 'Rechazadas'),
  ];

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) {
        return Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              SearchFieldDebounced(
                hintText: 'Buscar por solicitante, teléfono o motivo...',
                onChanged: (value) {
                  controller.setSearchQuery(value);
                  onFilterChanged();
                },
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: _statusOptions.map((option) {
                  final selected = controller.statusFilter == option.$1;
                  return FilterChip(
                    label: Text(option.$2),
                    selected: selected,
                    onSelected: (_) {
                      controller.setStatusFilter(option.$1);
                      onFilterChanged();
                    },
                  );
                }).toList(),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({
    required this.onRetry,
    required this.onApprove,
    required this.onReject,
  });

  final VoidCallback onRetry;
  final ValueChanged<AppointmentRequestInDb> onApprove;
  final ValueChanged<AppointmentRequestInDb> onReject;

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ReadAppointmentRequestCubit,
        ReadAppointmentRequestState>(
      builder: (context, state) {
        return switch (state) {
          ReadAppointmentRequestLoading() => const Center(
            child: CircularProgressIndicator(),
          ),
          ReadAppointmentRequestError(:final message) => Padding(
            padding: const EdgeInsets.all(24),
            child: ErrorBanner(message: message, onRetry: onRetry),
          ),
          ReadAppointmentRequestSuccess(:final items, :final deletedItems) =>
            () {
              final visible = items
                  .where((r) => !deletedItems.any((d) => d.id == r.id))
                  .toList();
              if (visible.isEmpty) {
                return const EmptyState(
                  icon: Icons.inbox_outlined,
                  title: 'No hay solicitudes de cita',
                  subtitle: 'No se encontraron solicitudes con los filtros actuales.',
                );
              }
              return ListView.separated(
                padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                itemCount: visible.length,
                separatorBuilder: (_, _) => const SizedBox(height: 10),
                itemBuilder: (context, index) => _RequestCard(
                  request: visible[index],
                  onApprove: () => onApprove(visible[index]),
                  onReject: () => onReject(visible[index]),
                ),
              );
            }(),
          _ => const SizedBox.shrink(),
        };
      },
    );
  }
}

class _RequestCard extends StatelessWidget {
  const _RequestCard({
    required this.request,
    required this.onApprove,
    required this.onReject,
  });

  final AppointmentRequestInDb request;
  final VoidCallback onApprove;
  final VoidCallback onReject;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final dateFmt = DateFormat('dd/MM/yyyy HH:mm');
    final badge = _statusBadgeData(context, request.status);
    final isPending = request.status == AppointmentRequestStatus.pending;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      StatusBadge(label: badge.$1, color: badge.$2),
                      if (request.preferredStartAt != null) ...[
                        const SizedBox(width: 10),
                        Text(
                          'Fecha preferida: ${dateFmt.format(DateTime.fromMillisecondsSinceEpoch(request.preferredStartAt!))}',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    request.requesterName,
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    request.reason,
                    style: theme.textTheme.bodyMedium,
                  ),
                  const SizedBox(height: 6),
                  Row(
                    children: [
                      Icon(
                        Icons.phone_outlined,
                        size: 15,
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                      const SizedBox(width: 4),
                      Text(
                        request.phone,
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                  if (request.rejectionReason != null &&
                      request.rejectionReason!.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(
                      'Motivo de rechazo: ${request.rejectionReason}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.error,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            if (isPending) ...[
              const SizedBox(width: 12),
              Wrap(
                spacing: 8,
                children: [
                  OutlinedButton(
                    onPressed: onReject,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: theme.colorScheme.error,
                    ),
                    child: const Text('Rechazar'),
                  ),
                  FilledButton(
                    onPressed: onApprove,
                    child: const Text('Aprobar'),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }

  (String, Color) _statusBadgeData(BuildContext context, String status) {
    final scheme = Theme.of(context).colorScheme;
    return switch (status) {
      AppointmentRequestStatus.pending => ('Pendiente', const Color(0xFFB54708)),
      AppointmentRequestStatus.approved => ('Aprobada', const Color(0xFF067647)),
      AppointmentRequestStatus.rejected => ('Rechazada', scheme.error),
      AppointmentRequestStatus.cancelled => ('Cancelada', scheme.outline),
      _ => (status, scheme.outline),
    };
  }
}
