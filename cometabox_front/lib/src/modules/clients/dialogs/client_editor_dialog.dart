import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../widgets/common/error_banner.dart';
import '../controllers/clients_view_controller.dart';

/// Diálogo editor de clientes (patrón OKF `showXxx`).
Future<bool?> showClientEditorDialog(
  BuildContext context, {
  ClientInDb? initial,
}) {
  final writeCubit = context.read<WriteClientCubit>();
  return showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (_) => BlocProvider.value(
      value: writeCubit,
      child: _ClientEditorDialog(initial: initial),
    ),
  );
}

class _ClientEditorDialog extends StatefulWidget {
  const _ClientEditorDialog({this.initial});

  final ClientInDb? initial;

  @override
  State<_ClientEditorDialog> createState() => _ClientEditorDialogState();
}

class _ClientEditorDialogState extends State<_ClientEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final ClientsViewController _controller;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    _controller = ClientsViewController();
    _controller.initFromClient(widget.initial);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _submit() {
    if (!_formKey.currentState!.validate()) return;
    final writeCubit = context.read<WriteClientCubit>();
    if (_isEditing) {
      writeCubit.update(widget.initial!.id, _controller.toUpdateClient());
    } else {
      writeCubit.create(_controller.toCreateClient());
    }
  }

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<WriteClientCubit, WriteClientState>(
      listener: (context, state) {
        if (state is ClientCreated || state is ClientUpdated) {
          Navigator.of(context).pop(true);
        }
      },
      builder: (context, writeState) {
        final isLoading = writeState is WritingClient;
        final errorMessage = writeState is WriteClientError
            ? writeState.message
            : null;

        return AlertDialog(
          title: Text(_isEditing ? 'Editar cliente' : 'Nuevo cliente'),
          content: SizedBox(
            width: 440,
            child: Form(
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
                    TextFormField(
                      controller: _controller.fullNameController,
                      enabled: !isLoading,
                      decoration: const InputDecoration(
                        labelText: 'Nombre completo *',
                      ),
                      validator: (v) => (v == null || v.trim().isEmpty)
                          ? 'El nombre es obligatorio'
                          : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _controller.phoneController,
                      enabled: !isLoading,
                      keyboardType: TextInputType.phone,
                      decoration: const InputDecoration(
                        labelText: 'Teléfono *',
                      ),
                      validator: (v) => (v == null || v.trim().isEmpty)
                          ? 'El teléfono es obligatorio'
                          : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _controller.emailController,
                      enabled: !isLoading,
                      keyboardType: TextInputType.emailAddress,
                      decoration: const InputDecoration(
                        labelText: 'Correo electrónico',
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _controller.notesController,
                      enabled: !isLoading,
                      maxLines: 3,
                      decoration: const InputDecoration(
                        labelText: 'Notas',
                      ),
                    ),
                  ],
                ),
              ),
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
                  : Text(_isEditing ? 'Guardar cambios' : 'Crear cliente'),
            ),
          ],
        );
      },
    );
  }
}
