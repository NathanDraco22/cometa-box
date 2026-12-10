import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/appointments_view_controller.dart';
import '../dialogs/appointment_editor_dialog.dart';

class AppointmentsScreen extends StatelessWidget {
  const AppointmentsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadAppointmentCubit(
            RepositoryProvider.of<AppointmentsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteAppointmentCubit(
            RepositoryProvider.of<AppointmentsRepository>(ctx),
          ),
        ),
        BlocProvider(
          create: (ctx) => ReadClientCubit(
            RepositoryProvider.of<ClientsRepository>(ctx),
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
  late final AppointmentsViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AppointmentsViewController();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _reload() {
    context.read<ReadAppointmentCubit>().getAll(
      params: _controller.toQueryParams(),
    );
  }

  List<ClientInDb> _loadedClients(BuildContext context) {
    final clientState = context.read<ReadClientCubit>().state;
    if (clientState is ReadClientSuccess) {
      return clientState.items
          .where(
            (c) => !clientState.deletedItems.any((deleted) => deleted.id == c.id),
          )
          .toList();
    }
    return const [];
  }

  Future<void> _openEditor({AppointmentInDb? initial}) async {
    final clients = _loadedClients(context);
    await showAppointmentEditorDialog(
      context,
      initial: initial,
      clients: clients,
    );
  }

  Future<void> _confirmDelete(AppointmentInDb appointment) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar cita',
      message:
          '¿Seguro que deseas eliminar la cita de ${appointment.clientName}?',
    );
    if (!confirmed || !mounted) return;
    context.read<WriteAppointmentCubit>().delete(appointment.id);
  }

  Future<void> _pickDateFilter() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _controller.dateFilter ?? DateTime.now(),
      firstDate: DateTime(2020),
      lastDate: DateTime(2035),
    );
    if (picked != null) {
      _controller.setDateFilter(picked);
      _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteAppointmentCubit, WriteAppointmentState>(
      listener: (context, state) {
        switch (state) {
          case AppointmentCreated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Cita creada para ${item.clientName}')),
            );
          case AppointmentUpdated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Cita actualizada para ${item.clientName}'),
              ),
            );
          case AppointmentDeleted(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Cita eliminada (${item.clientName})'),
              ),
            );
          case WriteAppointmentError(:final message):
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
              title: 'Agenda',
              subtitle: 'Gestión de citas y programación',
              actions: [
                OutlinedButton.icon(
                  onPressed: _reload,
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('Actualizar'),
                ),
                FilledButton.icon(
                  onPressed: () => _openEditor(),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Nueva Cita'),
                ),
              ],
            ),
            _FiltersBar(
              controller: _controller,
              onFilterChanged: _reload,
              onPickDate: _pickDateFilter,
            ),
            Expanded(
              child: _Body(
                onRetry: _reload,
                onEdit: (appointment) => _openEditor(initial: appointment),
                onDelete: _confirmDelete,
                onCreate: () => _openEditor(),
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
    required this.onPickDate,
  });

  final AppointmentsViewController controller;
  final VoidCallback onFilterChanged;
  final VoidCallback onPickDate;

  static const _statusOptions = <(String?, String)>[
    (null, 'Todos'),
    (AppointmentStatus.scheduled, 'Programada'),
    (AppointmentStatus.confirmed, 'Confirmada'),
    (AppointmentStatus.completed, 'Completada'),
    (AppointmentStatus.cancelled, 'Cancelada'),
    (AppointmentStatus.noShow, 'No asistió'),
  ];

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('dd/MM/yyyy');
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) {
        return Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: SearchFieldDebounced(
                      hintText: 'Buscar por cliente, motivo o título...',
                      onChanged: (value) {
                        controller.setSearchQuery(value);
                        onFilterChanged();
                      },
                    ),
                  ),
                  const SizedBox(width: 12),
                  OutlinedButton.icon(
                    onPressed: onPickDate,
                    icon: const Icon(Icons.calendar_today_outlined, size: 18),
                    label: Text(
                      controller.dateFilter != null
                          ? dateFormat.format(controller.dateFilter!)
                          : 'Filtrar fecha',
                    ),
                  ),
                  if (controller.dateFilter != null) ...[
                    const SizedBox(width: 4),
                    IconButton(
                      tooltip: 'Limpiar fecha',
                      onPressed: () {
                        controller.setDateFilter(null);
                        onFilterChanged();
                      },
                      icon: const Icon(Icons.clear, size: 18),
                    ),
                  ],
                ],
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
    required this.onEdit,
    required this.onDelete,
    required this.onCreate,
  });

  final VoidCallback onRetry;
  final ValueChanged<AppointmentInDb> onEdit;
  final ValueChanged<AppointmentInDb> onDelete;
  final VoidCallback onCreate;

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ReadAppointmentCubit, ReadAppointmentState>(
      builder: (context, state) {
        return switch (state) {
          ReadAppointmentLoading() => const Center(
            child: CircularProgressIndicator(),
          ),
          ReadAppointmentError(:final message) => Padding(
            padding: const EdgeInsets.all(24),
            child: ErrorBanner(message: message, onRetry: onRetry),
          ),
          ReadAppointmentSuccess(:final items, :final deletedItems) => () {
            final visible = items
                .where((a) => !deletedItems.any((d) => d.id == a.id))
                .toList();
            if (visible.isEmpty) {
              return EmptyState(
                icon: Icons.event_busy_outlined,
                title: 'No hay citas registradas',
                subtitle: 'Crea una nueva cita o ajusta los filtros de búsqueda.',
                action: FilledButton.icon(
                  onPressed: onCreate,
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Nueva Cita'),
                ),
              );
            }
            return ListView.separated(
              padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
              itemCount: visible.length,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) => _AppointmentCard(
                appointment: visible[index],
                onEdit: () => onEdit(visible[index]),
                onDelete: () => onDelete(visible[index]),
              ),
            );
          }(),
          _ => const SizedBox.shrink(),
        };
      },
    );
  }
}

class _AppointmentCard extends StatelessWidget {
  const _AppointmentCard({
    required this.appointment,
    required this.onEdit,
    required this.onDelete,
  });

  final AppointmentInDb appointment;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final dateFmt = DateFormat('dd/MM/yyyy');
    final timeFmt = DateFormat('HH:mm');
    final start = DateTime.fromMillisecondsSinceEpoch(appointment.startAt);
    final end = DateTime.fromMillisecondsSinceEpoch(appointment.endAt);
    final displayTitle = (appointment.title?.isNotEmpty ?? false)
        ? appointment.title!
        : appointment.reason;

    final badge = _statusBadgeData(context, appointment.status);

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
                      const SizedBox(width: 10),
                      Text(
                        '${dateFmt.format(start)} • ${timeFmt.format(start)} - ${timeFmt.format(end)}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    displayTitle,
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  if (appointment.title != null &&
                      appointment.title!.isNotEmpty &&
                      appointment.reason.isNotEmpty) ...[
                    const SizedBox(height: 2),
                    Text(
                      appointment.reason,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 16,
                    runSpacing: 4,
                    children: [
                      _MetaChip(
                        icon: Icons.person_outline,
                        label: appointment.clientName,
                      ),
                      if (appointment.clientPhone.isNotEmpty)
                        _MetaChip(
                          icon: Icons.phone_outlined,
                          label: appointment.clientPhone,
                        ),
                      if (appointment.assignedUserName.isNotEmpty)
                        _MetaChip(
                          icon: Icons.badge_outlined,
                          label: appointment.assignedUserName,
                        ),
                    ],
                  ),
                ],
              ),
            ),
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  tooltip: 'Editar',
                  onPressed: onEdit,
                  icon: const Icon(Icons.edit_outlined),
                ),
                IconButton(
                  tooltip: 'Eliminar',
                  onPressed: onDelete,
                  color: theme.colorScheme.error,
                  icon: const Icon(Icons.delete_outline),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  (String, Color) _statusBadgeData(BuildContext context, String status) {
    final scheme = Theme.of(context).colorScheme;
    return switch (status) {
      AppointmentStatus.scheduled => ('Programada', scheme.primary),
      AppointmentStatus.confirmed => ('Confirmada', const Color(0xFF067647)),
      AppointmentStatus.completed => ('Completada', scheme.secondary),
      AppointmentStatus.cancelled => ('Cancelada', scheme.error),
      AppointmentStatus.noShow => ('No asistió', const Color(0xFFB54708)),
      _ => (status, scheme.outline),
    };
  }
}

class _MetaChip extends StatelessWidget {
  const _MetaChip({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 15, color: theme.colorScheme.onSurfaceVariant),
        const SizedBox(width: 4),
        Text(
          label,
          style: theme.textTheme.bodySmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
      ],
    );
  }
}
