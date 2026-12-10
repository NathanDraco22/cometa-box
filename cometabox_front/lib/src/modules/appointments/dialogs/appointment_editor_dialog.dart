import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/appointments_view_controller.dart';

/// Diálogo editor de citas (patrón OKF `showXxx`).
Future<bool?> showAppointmentEditorDialog(
  BuildContext context, {
  AppointmentInDb? initial,
  List<ClientInDb> clients = const [],
}) {
  final writeCubit = context.read<WriteAppointmentCubit>();
  return showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (_) => BlocProvider.value(
      value: writeCubit,
      child: _AppointmentEditorDialog(initial: initial, clients: clients),
    ),
  );
}

class _AppointmentEditorDialog extends StatefulWidget {
  const _AppointmentEditorDialog({this.initial, this.clients = const []});

  final AppointmentInDb? initial;
  final List<ClientInDb> clients;

  @override
  State<_AppointmentEditorDialog> createState() =>
      _AppointmentEditorDialogState();
}

class _AppointmentEditorDialogState extends State<_AppointmentEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final AppointmentsViewController _controller;
  String? _validationError;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    _controller = AppointmentsViewController();
    _controller.initFromAppointment(widget.initial);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _controller.selectedDate,
      firstDate: DateTime(2020),
      lastDate: DateTime(2035),
    );
    if (picked != null) {
      _controller.setSelectedDate(picked);
    }
  }

  Future<void> _pickStartTime() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: _controller.startTime,
    );
    if (picked != null) {
      _controller.setStartTime(picked);
    }
  }

  Future<void> _pickEndTime() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: _controller.endTime,
    );
    if (picked != null) {
      _controller.setEndTime(picked);
    }
  }

  void _submit() {
    setState(() => _validationError = null);
    if (!_formKey.currentState!.validate()) return;

    if (_controller.selectedClientId == null ||
        _controller.selectedClientId!.isEmpty) {
      setState(() => _validationError = 'Selecciona un cliente para la cita.');
      return;
    }

    if (!_controller.isTimeRangeValid) {
      setState(
        () => _validationError =
            'La hora de finalización debe ser posterior a la hora de inicio.',
      );
      return;
    }

    final writeCubit = context.read<WriteAppointmentCubit>();
    if (_isEditing) {
      writeCubit.update(widget.initial!.id, _controller.toUpdateAppointment());
    } else {
      final session = getIt<AppSessionCubit>().state;
      final user = session.currentUser;
      writeCubit.create(
        _controller.toCreateAppointment(
          assignedUserId: user?.id ?? '',
          assignedUserName: user?.fullName ?? '',
          createdByUserId: user?.id ?? '',
          branchId: session.currentBranchId,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('dd/MM/yyyy');

    return BlocConsumer<WriteAppointmentCubit, WriteAppointmentState>(
      listener: (context, state) {
        if (state is AppointmentCreated || state is AppointmentUpdated) {
          Navigator.of(context).pop(true);
        }
      },
      builder: (context, writeState) {
        final isLoading = writeState is WritingAppointment;
        final errorMessage = writeState is WriteAppointmentError
            ? writeState.message
            : _validationError;

        return AlertDialog(
          title: Text(_isEditing ? 'Editar cita' : 'Nueva cita'),
          content: SizedBox(
            width: 480,
            child: ListenableBuilder(
              listenable: _controller,
              builder: (context, _) {
                final clientItems = _buildClientDropdownItems();
                return Form(
                  key: _formKey,
                  child: SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        if (errorMessage != null) ...[
                          ErrorBanner(message: errorMessage),
                          const SizedBox(height: 12),
                        ],
                        DropdownButtonFormField<String>(
                          value: clientItems.any(
                            (i) => i.value == _controller.selectedClientId,
                          )
                              ? _controller.selectedClientId
                              : null,
                          decoration: const InputDecoration(
                            labelText: 'Cliente *',
                          ),
                          items: clientItems,
                          onChanged: isLoading
                              ? null
                              : (id) {
                                  if (id == null) return;
                                  final match = widget.clients
                                      .where((c) => c.id == id)
                                      .firstOrNull;
                                  if (match != null) {
                                    _controller.selectClient(match);
                                  }
                                },
                          validator: (v) => (v == null || v.isEmpty)
                              ? 'Selecciona un cliente'
                              : null,
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _controller.titleController,
                          enabled: !isLoading,
                          decoration: const InputDecoration(
                            labelText: 'Título',
                            hintText: 'Ej. Consulta general',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _controller.descriptionController,
                          enabled: !isLoading,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText: 'Motivo / Descripción *',
                          ),
                          validator: (value) {
                            final text = value?.trim() ?? '';
                            final title =
                                _controller.titleController.text.trim();
                            if (text.isEmpty && title.isEmpty) {
                              return 'Ingresa el motivo o descripción de la cita';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              flex: 2,
                              child: OutlinedButton.icon(
                                onPressed: isLoading ? null : _pickDate,
                                icon: const Icon(
                                  Icons.calendar_today_outlined,
                                  size: 18,
                                ),
                                label: Text(
                                  dateFormat.format(_controller.selectedDate),
                                ),
                              ),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: OutlinedButton.icon(
                                onPressed: isLoading ? null : _pickStartTime,
                                icon: const Icon(Icons.access_time, size: 18),
                                label: Text(_controller.startTime.format(context)),
                              ),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: OutlinedButton.icon(
                                onPressed: isLoading ? null : _pickEndTime,
                                icon: const Icon(Icons.access_time, size: 18),
                                label: Text(_controller.endTime.format(context)),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<String>(
                          value: _controller.status,
                          decoration: const InputDecoration(
                            labelText: 'Estado',
                          ),
                          items: const [
                            DropdownMenuItem(
                              value: AppointmentStatus.scheduled,
                              child: Text('Programada'),
                            ),
                            DropdownMenuItem(
                              value: AppointmentStatus.confirmed,
                              child: Text('Confirmada'),
                            ),
                            DropdownMenuItem(
                              value: AppointmentStatus.completed,
                              child: Text('Completada'),
                            ),
                            DropdownMenuItem(
                              value: AppointmentStatus.cancelled,
                              child: Text('Cancelada'),
                            ),
                            DropdownMenuItem(
                              value: AppointmentStatus.noShow,
                              child: Text('No asistió'),
                            ),
                          ],
                          onChanged: isLoading
                              ? null
                              : (v) {
                                  if (v != null) _controller.setStatus(v);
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
              onPressed: isLoading ? null : () => Navigator.of(context).pop(),
              child: const Text('Cancelar'),
            ),
            FilledButton(
              onPressed: isLoading ? null : _submit,
              child: isLoading
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(_isEditing ? 'Guardar cambios' : 'Crear cita'),
            ),
          ],
        );
      },
    );
  }

  List<DropdownMenuItem<String>> _buildClientDropdownItems() {
    final items = widget.clients
        .map(
          (c) => DropdownMenuItem<String>(
            value: c.id,
            child: Text('${c.fullName} (${c.phone})'),
          ),
        )
        .toList();

    final selectedId = _controller.selectedClientId;
    if (selectedId != null &&
        selectedId.isNotEmpty &&
        !widget.clients.any((c) => c.id == selectedId)) {
      items.insert(
        0,
        DropdownMenuItem<String>(
          value: selectedId,
          child: Text(_controller.selectedClientName ?? selectedId),
        ),
      );
    }
    return items;
  }
}
