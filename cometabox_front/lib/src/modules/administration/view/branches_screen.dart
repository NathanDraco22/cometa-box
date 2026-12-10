import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/branches_view_controller.dart';
import '../dialogs/branch_editor_dialog.dart';

class BranchesScreen extends StatefulWidget {
  const BranchesScreen({super.key});

  @override
  State<BranchesScreen> createState() => _BranchesScreenState();
}

class _BranchesScreenState extends State<BranchesScreen> {
  late final BranchesViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = BranchesViewController();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) =>
              ReadBranchCubit(RepositoryProvider.of<BranchesRepository>(ctx))
                ..getAll(),
        ),
        BlocProvider(
          create: (ctx) =>
              WriteBranchCubit(RepositoryProvider.of<BranchesRepository>(ctx)),
        ),
      ],
      child: _RootScaffold(viewController: _viewController),
    );
  }
}

class _RootScaffold extends StatelessWidget {
  const _RootScaffold({required this.viewController});

  final BranchesViewController viewController;

  Future<void> _onCreate(BuildContext context) async {
    final result = await showBranchEditorDialog(context);
    if (result == null || !context.mounted) return;
    await context.read<WriteBranchCubit>().create(result.toCreateBranch());
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteBranchCubit, WriteBranchState>(
      listener: (context, state) {
        switch (state) {
          case BranchCreated(:final item):
            getIt<AppSessionCubit>().refreshBranches();
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Sucursal "${item.name}" creada')),
            );
          case BranchUpdated(:final item):
            getIt<AppSessionCubit>().refreshBranches();
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Sucursal "${item.name}" actualizada')),
            );
          case BranchDeleted(:final item):
            getIt<AppSessionCubit>().refreshBranches();
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Sucursal "${item.name}" eliminada')),
            );
          case WriteBranchError(:final message):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(message),
                backgroundColor: Theme.of(context).colorScheme.error,
              ),
            );
          default:
        }
      },
      child: Scaffold(
        body: Column(
          children: [
            PageHeader(
              title: 'Sucursales',
              subtitle: 'Administra las sedes y su estado de operación.',
              actions: [
                OutlinedButton.icon(
                  onPressed: () => context.go('/admin'),
                  icon: const Icon(Icons.arrow_back, size: 18),
                  label: const Text('Administración'),
                ),
                IconButton(
                  tooltip: 'Recargar',
                  onPressed: () => context.read<ReadBranchCubit>().getAll(),
                  icon: const Icon(Icons.refresh),
                ),
                FilledButton.icon(
                  onPressed: () => _onCreate(context),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Nueva sucursal'),
                ),
              ],
            ),
            Expanded(child: _Body(viewController: viewController)),
          ],
        ),
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({required this.viewController});

  final BranchesViewController viewController;

  Future<void> _onEdit(BuildContext context, BranchInDb branch) async {
    final result = await showBranchEditorDialog(context, initial: branch);
    if (result == null || !context.mounted) return;
    await context.read<WriteBranchCubit>().update(
      branch.id,
      result.toUpdateBranch(),
    );
  }

  Future<void> _onDelete(BuildContext context, BranchInDb branch) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar sucursal',
      message: '¿Seguro que deseas eliminar la sucursal "${branch.name}"?',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteBranchCubit>().delete(branch.id);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
          child: ListenableBuilder(
            listenable: viewController,
            builder: (context, _) {
              return Row(
                children: [
                  Expanded(
                    child: SearchFieldDebounced(
                      hintText: 'Buscar por nombre, RUC, dirección o teléfono...',
                      onChanged: viewController.setSearchQuery,
                    ),
                  ),
                  const SizedBox(width: 12),
                  FilterChip(
                    label: const Text('Solo activas'),
                    selected: viewController.onlyActive,
                    onSelected: viewController.setOnlyActive,
                  ),
                ],
              );
            },
          ),
        ),
        Expanded(
          child: BlocBuilder<ReadBranchCubit, ReadBranchState>(
            builder: (context, state) {
              if (state is ReadBranchLoading) {
                return const Center(child: CircularProgressIndicator());
              }
              if (state is ReadBranchError) {
                return Padding(
                  padding: const EdgeInsets.all(24),
                  child: ErrorBanner(
                    message: state.message,
                    onRetry: () => context.read<ReadBranchCubit>().getAll(),
                  ),
                );
              }
              if (state is ReadBranchSuccess) {
                return ListenableBuilder(
                  listenable: viewController,
                  builder: (context, _) {
                    final filtered = viewController.filterBranches(
                      state.items,
                      deletedItems: state.deletedItems,
                    );
                    if (filtered.isEmpty) {
                      return const EmptyState(
                        icon: Icons.store_mall_directory_outlined,
                        title: 'Sin sucursales',
                        subtitle:
                            'No se encontraron sucursales con los filtros actuales.',
                      );
                    }
                    return ListView.separated(
                      padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                      itemCount: filtered.length,
                      separatorBuilder: (_, _) => const SizedBox(height: 10),
                      itemBuilder: (context, index) {
                        final branch = filtered[index];
                        return _BranchTile(
                          branch: branch,
                          onEdit: () => _onEdit(context, branch),
                          onDelete: () => _onDelete(context, branch),
                        );
                      },
                    );
                  },
                );
              }
              return const SizedBox.shrink();
            },
          ),
        ),
      ],
    );
  }
}

class _BranchTile extends StatelessWidget {
  const _BranchTile({
    required this.branch,
    required this.onEdit,
    required this.onDelete,
  });

  final BranchInDb branch;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isOrigin = branch.id == AppointmentClient.defaultBranchId;
    final details = <String>[
      if (branch.idCard.isNotEmpty) 'ID: ${branch.idCard}',
      if (branch.phone.isNotEmpty) 'Tel: ${branch.phone}',
      if (branch.email.isNotEmpty) branch.email,
      if (branch.address.isNotEmpty) branch.address,
    ];

    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 10,
        ),
        leading: CircleAvatar(
          backgroundColor: theme.colorScheme.primaryContainer,
          child: Icon(
            Icons.store_outlined,
            color: theme.colorScheme.onPrimaryContainer,
          ),
        ),
        title: Row(
          children: [
            Flexible(
              child: Text(
                branch.name,
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            const SizedBox(width: 8),
            StatusBadge(
              label: branch.isActive ? 'Activa' : 'Inactiva',
              color: branch.isActive
                  ? const Color(0xFF067647)
                  : theme.colorScheme.outline,
            ),
            if (isOrigin) ...[
              const SizedBox(width: 6),
              StatusBadge(
                label: 'Principal',
                color: theme.colorScheme.primary,
              ),
            ],
          ],
        ),
        subtitle: details.isEmpty
            ? null
            : Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(details.join(' · ')),
              ),
        trailing: Wrap(
          spacing: 4,
          children: [
            IconButton(
              tooltip: 'Editar',
              onPressed: onEdit,
              icon: const Icon(Icons.edit_outlined),
            ),
            if (!isOrigin)
              IconButton(
                tooltip: 'Eliminar',
                onPressed: onDelete,
                icon: Icon(
                  Icons.delete_outline,
                  color: theme.colorScheme.error,
                ),
              ),
          ],
        ),
      ),
    );
  }
}
