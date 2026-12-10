import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../cubits/app_session/app_session_cubit.dart';
import '../../../cubits/app_session/app_session_state.dart';
import '../../../widgets/dialogs/branch_selection_dialog.dart';

class _NavItemData {
  const _NavItemData({
    required this.label,
    required this.icon,
  });

  final String label;
  final IconData icon;
}

const List<_NavItemData> _navItems = [
  _NavItemData(label: 'Inicio', icon: Icons.dashboard_outlined),
  _NavItemData(label: 'Citas', icon: Icons.calendar_month_outlined),
  _NavItemData(label: 'Solicitudes', icon: Icons.mark_email_unread_outlined),
  _NavItemData(label: 'Clientes', icon: Icons.people_outline),
  _NavItemData(label: 'Productos', icon: Icons.inventory_2_outlined),
  _NavItemData(label: 'Facturas', icon: Icons.receipt_long_outlined),
  _NavItemData(label: 'Recibos', icon: Icons.payments_outlined),
  _NavItemData(label: 'Devoluciones', icon: Icons.assignment_return_outlined),
  _NavItemData(label: 'Mov. de Caja', icon: Icons.point_of_sale_outlined),
  _NavItemData(
    label: 'Administración',
    icon: Icons.admin_panel_settings_outlined,
  ),
];

class HomeMenusScreen extends StatelessWidget {
  const HomeMenusScreen({
    super.key,
    required this.navigationShell,
  });

  final StatefulNavigationShell navigationShell;

  void _onSelectBranch(BuildContext context, int index) {
    navigationShell.goBranch(
      index,
      initialLocation: index == navigationShell.currentIndex,
    );
  }

  @override
  Widget build(BuildContext context) {
    final isWide = MediaQuery.sizeOf(context).width >= 860;

    if (isWide) {
      return Scaffold(
        body: Row(
          children: [
            _SideNav(
              currentIndex: navigationShell.currentIndex,
              onDestinationSelected: (index) => _onSelectBranch(context, index),
            ),
            Expanded(child: navigationShell),
          ],
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: Text(_navItems[navigationShell.currentIndex].label),
      ),
      drawer: Drawer(
        width: 260,
        child: _SideNav(
          currentIndex: navigationShell.currentIndex,
          onDestinationSelected: (index) {
            Navigator.of(context).pop();
            _onSelectBranch(context, index);
          },
        ),
      ),
      body: navigationShell,
    );
  }
}

class _SideNav extends StatelessWidget {
  const _SideNav({
    required this.currentIndex,
    required this.onDestinationSelected,
  });

  final int currentIndex;
  final ValueChanged<int> onDestinationSelected;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      width: 260,
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerLowest,
        border: Border(
          right: BorderSide(color: theme.colorScheme.outlineVariant),
        ),
      ),
      child: SafeArea(
        child: Column(
          children: [
            _SideNavHeader(theme: theme),
            const Divider(),
            Expanded(
              child: ListView.separated(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 12,
                ),
                itemCount: _navItems.length,
                separatorBuilder: (_, _) => const SizedBox(height: 4),
                itemBuilder: (context, index) {
                  final item = _navItems[index];
                  final selected = index == currentIndex;
                  return _SideNavItem(
                    label: item.label,
                    icon: item.icon,
                    selected: selected,
                    onTap: () => onDestinationSelected(index),
                  );
                },
              ),
            ),
            const Divider(),
            const _SideNavFooter(),
          ],
        ),
      ),
    );
  }
}

class _SideNavHeader extends StatelessWidget {
  const _SideNavHeader({required this.theme});

  final ThemeData theme;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 18, 16, 16),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: theme.colorScheme.primaryContainer,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(
              Icons.event_available_rounded,
              color: theme.colorScheme.primary,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'CometaBox',
                  style: theme.textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  'Gestión de Citas y Ventas',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _SideNavItem extends StatelessWidget {
  const _SideNavItem({
    required this.label,
    required this.icon,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final foregroundColor = selected
        ? theme.colorScheme.primary
        : theme.colorScheme.onSurfaceVariant;

    return Material(
      color: selected
          ? theme.colorScheme.primaryContainer.withAlpha(140)
          : Colors.transparent,
      borderRadius: BorderRadius.circular(10),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(10),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          child: Row(
            children: [
              Icon(icon, size: 20, color: foregroundColor),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  label,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: selected
                        ? theme.colorScheme.onPrimaryContainer
                        : theme.colorScheme.onSurface,
                    fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SideNavFooter extends StatelessWidget {
  const _SideNavFooter();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return BlocBuilder<AppSessionCubit, AppSessionState>(
      builder: (context, sessionState) {
        final sessionCubit = context.read<AppSessionCubit>();
        final branchLabel =
            sessionState.currentBranch?.name ?? sessionState.currentBranchId;
        final activeBranches = sessionState.branches
            .where((branch) => branch.isActive)
            .toList();
        final currentUser = sessionState.currentUser;

        return Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 10,
                ),
                decoration: BoxDecoration(
                  color: theme.colorScheme.surfaceContainerLow,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: theme.colorScheme.outlineVariant),
                ),
                child: Row(
                  children: [
                    Icon(
                      Icons.store_outlined,
                      size: 18,
                      color: theme.colorScheme.primary,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Sucursal activa',
                            style: theme.textTheme.labelSmall?.copyWith(
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                          ),
                          Text(
                            branchLabel,
                            style: theme.textTheme.bodySmall?.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ],
                      ),
                    ),
                    if (sessionState.hasMultipleBranches)
                      IconButton(
                        tooltip: 'Cambiar sucursal',
                        icon: const Icon(Icons.swap_horiz, size: 20),
                        onPressed: () async {
                          final res = await showBranchSelectionDialog(
                            context,
                            activeBranches,
                          );
                          if (res != null && context.mounted) {
                            await sessionCubit.changeBranch(res.id);
                          }
                        },
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  CircleAvatar(
                    radius: 18,
                    backgroundColor: theme.colorScheme.secondaryContainer,
                    child: Icon(
                      Icons.person_outline,
                      size: 18,
                      color: theme.colorScheme.onSecondaryContainer,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          currentUser?.fullName ?? 'Usuario',
                          style: theme.textTheme.bodySmall?.copyWith(
                            fontWeight: FontWeight.w600,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                        Text(
                          currentUser?.role ?? '',
                          style: theme.textTheme.labelSmall?.copyWith(
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    tooltip: 'Cerrar sesión',
                    icon: const Icon(Icons.logout_outlined, size: 20),
                    onPressed: () => sessionCubit.logout(),
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }
}
