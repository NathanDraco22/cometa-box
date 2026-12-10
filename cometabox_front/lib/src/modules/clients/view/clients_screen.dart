import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/clients_view_controller.dart';
import '../dialogs/client_editor_dialog.dart';

class ClientsScreen extends StatelessWidget {
  const ClientsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) => ReadClientCubit(
            RepositoryProvider.of<ClientsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteClientCubit(
            RepositoryProvider.of<ClientsRepository>(ctx),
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
  late final ClientsViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = ClientsViewController();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _reload() {
    context.read<ReadClientCubit>().getAll(
      params: _controller.toQueryParams(),
    );
  }

  Future<void> _openEditor({ClientInDb? initial}) async {
    await showClientEditorDialog(context, initial: initial);
  }

  Future<void> _confirmDelete(ClientInDb client) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar cliente',
      message: '¿Seguro que deseas eliminar a ${client.fullName}?',
    );
    if (!confirmed || !mounted) return;
    context.read<WriteClientCubit>().delete(client.id);
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteClientCubit, WriteClientState>(
      listener: (context, state) {
        switch (state) {
          case ClientCreated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('${item.fullName} creado')),
            );
          case ClientUpdated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('${item.fullName} actualizado')),
            );
          case ClientDeleted(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('${item.fullName} eliminado')),
            );
          case WriteClientError(:final message):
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
              title: 'Clientes',
              subtitle: 'Directorio y administración de clientes',
              actions: [
                OutlinedButton.icon(
                  onPressed: _reload,
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('Actualizar'),
                ),
                FilledButton.icon(
                  onPressed: () => _openEditor(),
                  icon: const Icon(Icons.person_add_alt_1_outlined, size: 18),
                  label: const Text('Nuevo Cliente'),
                ),
              ],
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
              child: SearchFieldDebounced(
                hintText: 'Buscar por nombre o teléfono...',
                onChanged: (value) {
                  _controller.setSearchQuery(value);
                  _reload();
                },
              ),
            ),
            Expanded(
              child: _Body(
                onRetry: _reload,
                onEdit: (client) => _openEditor(initial: client),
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

class _Body extends StatelessWidget {
  const _Body({
    required this.onRetry,
    required this.onEdit,
    required this.onDelete,
    required this.onCreate,
  });

  final VoidCallback onRetry;
  final ValueChanged<ClientInDb> onEdit;
  final ValueChanged<ClientInDb> onDelete;
  final VoidCallback onCreate;

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ReadClientCubit, ReadClientState>(
      builder: (context, state) {
        return switch (state) {
          ReadClientLoading() => const Center(
            child: CircularProgressIndicator(),
          ),
          ReadClientError(:final message) => Padding(
            padding: const EdgeInsets.all(24),
            child: ErrorBanner(message: message, onRetry: onRetry),
          ),
          ReadClientSuccess(:final items, :final deletedItems) => () {
            final visible = items
                .where((c) => !deletedItems.any((d) => d.id == c.id))
                .toList();
            if (visible.isEmpty) {
              return EmptyState(
                icon: Icons.people_outline,
                title: 'No hay clientes registrados',
                subtitle: 'Agrega un cliente para comenzar.',
                action: FilledButton.icon(
                  onPressed: onCreate,
                  icon: const Icon(Icons.person_add_alt_1_outlined, size: 18),
                  label: const Text('Nuevo Cliente'),
                ),
              );
            }
            return ListView.separated(
              padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
              itemCount: visible.length,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) => _ClientCard(
                client: visible[index],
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

class _ClientCard extends StatelessWidget {
  const _ClientCard({
    required this.client,
    required this.onEdit,
    required this.onDelete,
  });

  final ClientInDb client;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            CircleAvatar(
              backgroundColor: theme.colorScheme.primaryContainer,
              foregroundColor: theme.colorScheme.onPrimaryContainer,
              child: Text(
                client.fullName.isNotEmpty
                    ? client.fullName[0].toUpperCase()
                    : '?',
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    client.fullName,
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Wrap(
                    spacing: 16,
                    runSpacing: 4,
                    children: [
                      Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.phone_outlined,
                            size: 15,
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            client.phone,
                            style: theme.textTheme.bodySmall?.copyWith(
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                          ),
                        ],
                      ),
                      if (client.email != null && client.email!.isNotEmpty)
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              Icons.email_outlined,
                              size: 15,
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                            const SizedBox(width: 4),
                            Text(
                              client.email!,
                              style: theme.textTheme.bodySmall?.copyWith(
                                color: theme.colorScheme.onSurfaceVariant,
                              ),
                            ),
                          ],
                        ),
                    ],
                  ),
                  if (client.notes != null && client.notes!.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(
                      client.notes!,
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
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
}
