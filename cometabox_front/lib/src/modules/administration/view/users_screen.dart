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
import '../controllers/users_view_controller.dart';
import '../dialogs/user_editor_dialog.dart';

class UsersScreen extends StatefulWidget {
  const UsersScreen({super.key});

  @override
  State<UsersScreen> createState() => _UsersScreenState();
}

class _UsersScreenState extends State<UsersScreen> {
  late final UsersViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = UsersViewController();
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
              ReadUserCubit(RepositoryProvider.of<UsersRepository>(ctx))
                ..getAll(),
        ),
        BlocProvider(
          create: (ctx) =>
              WriteUserCubit(RepositoryProvider.of<UsersRepository>(ctx)),
        ),
      ],
      child: _RootScaffold(viewController: _viewController),
    );
  }
}

class _RootScaffold extends StatelessWidget {
  const _RootScaffold({required this.viewController});

  final UsersViewController viewController;

  Future<void> _onCreate(BuildContext context) async {
    final branches = getIt<AppSessionCubit>().state.branches;
    final result = await showUserEditorDialog(context, branches: branches);
    if (result == null || !context.mounted) return;
    await context.read<WriteUserCubit>().create(result.toCreateUser());
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteUserCubit, WriteUserState>(
      listener: (context, state) {
        switch (state) {
          case UserCreated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Usuario "${item.fullName}" creado')),
            );
          case UserUpdated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Usuario "${item.fullName}" actualizado')),
            );
          case UserDeleted(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Usuario "${item.fullName}" eliminado')),
            );
          case WriteUserError(:final message):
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
              title: 'Usuarios',
              subtitle: 'Gestiona cuentas, roles y permisos de acceso.',
              actions: [
                OutlinedButton.icon(
                  onPressed: () => context.go('/admin'),
                  icon: const Icon(Icons.arrow_back, size: 18),
                  label: const Text('Administración'),
                ),
                IconButton(
                  tooltip: 'Recargar',
                  onPressed: () => context.read<ReadUserCubit>().getAll(),
                  icon: const Icon(Icons.refresh),
                ),
                FilledButton.icon(
                  onPressed: () => _onCreate(context),
                  icon: const Icon(Icons.person_add_alt_1, size: 18),
                  label: const Text('Nuevo usuario'),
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

  final UsersViewController viewController;

  Future<void> _onEdit(BuildContext context, UserInDb user) async {
    final branches = getIt<AppSessionCubit>().state.branches;
    final result = await showUserEditorDialog(
      context,
      initial: user,
      branches: branches,
    );
    if (result == null || !context.mounted) return;
    await context.read<WriteUserCubit>().update(user.id, result.toUpdateUser());
  }

  Future<void> _onDelete(BuildContext context, UserInDb user) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar usuario',
      message:
          '¿Seguro que deseas eliminar al usuario "${user.fullName}" (@${user.username})?',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteUserCubit>().delete(user.id);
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
              return Wrap(
                spacing: 12,
                runSpacing: 8,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  SizedBox(
                    width: 340,
                    child: SearchFieldDebounced(
                      hintText: 'Buscar por nombre, usuario, correo o teléfono...',
                      onChanged: viewController.setSearchQuery,
                    ),
                  ),
                  ChoiceChip(
                    label: const Text('Todos'),
                    selected: viewController.roleFilter == null,
                    onSelected: (_) => viewController.setRoleFilter(null),
                  ),
                  ChoiceChip(
                    label: const Text('Admin'),
                    selected: viewController.roleFilter == UserRole.admin,
                    onSelected: (_) =>
                        viewController.setRoleFilter(UserRole.admin),
                  ),
                  ChoiceChip(
                    label: const Text('Staff'),
                    selected: viewController.roleFilter == UserRole.staff,
                    onSelected: (_) =>
                        viewController.setRoleFilter(UserRole.staff),
                  ),
                  FilterChip(
                    label: const Text('Solo activos'),
                    selected: viewController.onlyActive,
                    onSelected: viewController.setOnlyActive,
                  ),
                ],
              );
            },
          ),
        ),
        Expanded(
          child: BlocBuilder<ReadUserCubit, ReadUserState>(
            builder: (context, state) {
              if (state is ReadUserLoading) {
                return const Center(child: CircularProgressIndicator());
              }
              if (state is ReadUserError) {
                return Padding(
                  padding: const EdgeInsets.all(24),
                  child: ErrorBanner(
                    message: state.message,
                    onRetry: () => context.read<ReadUserCubit>().getAll(),
                  ),
                );
              }
              if (state is ReadUserSuccess) {
                return ListenableBuilder(
                  listenable: viewController,
                  builder: (context, _) {
                    final filtered = viewController.filterUsers(
                      state.items,
                      deletedItems: state.deletedItems,
                    );
                    if (filtered.isEmpty) {
                      return const EmptyState(
                        icon: Icons.manage_accounts_outlined,
                        title: 'Sin usuarios',
                        subtitle:
                            'No se encontraron usuarios con los filtros actuales.',
                      );
                    }
                    return ListView.separated(
                      padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                      itemCount: filtered.length,
                      separatorBuilder: (_, _) => const SizedBox(height: 10),
                      itemBuilder: (context, index) {
                        final user = filtered[index];
                        return _UserTile(
                          user: user,
                          onEdit: () => _onEdit(context, user),
                          onDelete: () => _onDelete(context, user),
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

class _UserTile extends StatelessWidget {
  const _UserTile({
    required this.user,
    required this.onEdit,
    required this.onDelete,
  });

  final UserInDb user;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isAdmin = user.role == UserRole.admin;
    final details = <String>[
      '@${user.username}',
      if (user.email != null && user.email!.isNotEmpty) user.email!,
      if (user.phone != null && user.phone!.isNotEmpty) 'Tel: ${user.phone!}',
      if (user.canReceiveAppointments) 'Recibe citas',
    ];

    return Card(
      child: ListTile(
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 10,
        ),
        leading: CircleAvatar(
          backgroundColor: theme.colorScheme.primaryContainer,
          child: Text(
            user.fullName.isNotEmpty
                ? user.fullName[0].toUpperCase()
                : user.username[0].toUpperCase(),
            style: TextStyle(
              color: theme.colorScheme.onPrimaryContainer,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        title: Row(
          children: [
            Flexible(
              child: Text(
                user.fullName,
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            const SizedBox(width: 8),
            StatusBadge(
              label: isAdmin ? 'Admin' : 'Staff',
              color: isAdmin
                  ? theme.colorScheme.primary
                  : theme.colorScheme.secondary,
            ),
            const SizedBox(width: 6),
            StatusBadge(
              label: user.isActive ? 'Activo' : 'Inactivo',
              color: user.isActive
                  ? const Color(0xFF067647)
                  : theme.colorScheme.outline,
            ),
          ],
        ),
        subtitle: Padding(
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
