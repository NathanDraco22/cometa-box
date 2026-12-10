import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../widgets/common/page_header.dart';

class AdministrationScreen extends StatelessWidget {
  const AdministrationScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Column(
        children: [
          const PageHeader(
            title: 'Administración',
            subtitle:
                'Gestiona sucursales, usuarios, cuentas bancarias y configuración general.',
          ),
          Expanded(
            child: LayoutBuilder(
              builder: (context, constraints) {
                final crossAxisCount = constraints.maxWidth >= 960
                    ? 2
                    : 1;
                return SingleChildScrollView(
                  padding: const EdgeInsets.all(24),
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 1080),
                      child: GridView.count(
                        crossAxisCount: crossAxisCount,
                        shrinkWrap: true,
                        physics: const NeverScrollableScrollPhysics(),
                        mainAxisSpacing: 16,
                        crossAxisSpacing: 16,
                        childAspectRatio: crossAxisCount == 2 ? 2.6 : 2.9,
                        children: [
                          _AdminSectionCard(
                            icon: Icons.store_mall_directory_outlined,
                            title: 'Sucursales',
                            description:
                                'Administra las sedes del negocio, direcciones, teléfonos y estado activo.',
                            onTap: () => context.go('/admin/branches'),
                          ),
                          _AdminSectionCard(
                            icon: Icons.manage_accounts_outlined,
                            title: 'Usuarios',
                            description:
                                'Crea cuentas de acceso, asigna roles, sucursal por defecto y permisos.',
                            onTap: () => context.go('/admin/users'),
                          ),
                          _AdminSectionCard(
                            icon: Icons.account_balance_outlined,
                            title: 'Cuentas Bancarias',
                            description:
                                'Configura cuentas receptoras para pagos con tarjeta y transferencia.',
                            onTap: () => context.go('/admin/bank-accounts'),
                          ),
                          _AdminSectionCard(
                            icon: Icons.tune_outlined,
                            title: 'Configuración General',
                            description:
                                'Módulos activos, monedas, impuestos, etiquetas de precio y Telegram.',
                            onTap: () => context.go('/admin/settings'),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _AdminSectionCard extends StatelessWidget {
  const _AdminSectionCard({
    required this.icon,
    required this.title,
    required this.description,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String description;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Row(
            children: [
              Container(
                width: 52,
                height: 52,
                decoration: BoxDecoration(
                  color: theme.colorScheme.primaryContainer,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(
                  icon,
                  color: theme.colorScheme.onPrimaryContainer,
                  size: 28,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Icon(
                Icons.chevron_right,
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
