import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/bank_accounts_view_controller.dart';
import '../dialogs/bank_account_editor_dialog.dart';

class BankAccountsScreen extends StatefulWidget {
  const BankAccountsScreen({super.key});

  @override
  State<BankAccountsScreen> createState() => _BankAccountsScreenState();
}

class _BankAccountsScreenState extends State<BankAccountsScreen> {
  late final BankAccountsViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = BankAccountsViewController();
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
          create: (ctx) => ReadBankAccountCubit(
            RepositoryProvider.of<BankAccountsRepository>(ctx),
          )..getAll(),
        ),
        BlocProvider(
          create: (ctx) => WriteBankAccountCubit(
            RepositoryProvider.of<BankAccountsRepository>(ctx),
          ),
        ),
      ],
      child: _RootScaffold(viewController: _viewController),
    );
  }
}

class _RootScaffold extends StatelessWidget {
  const _RootScaffold({required this.viewController});

  final BankAccountsViewController viewController;

  Future<void> _onCreate(BuildContext context) async {
    final result = await showBankAccountEditorDialog(context);
    if (result == null || !context.mounted) return;
    await context.read<WriteBankAccountCubit>().create(
      result.toCreateBankAccount(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<WriteBankAccountCubit, WriteBankAccountState>(
      listener: (context, state) {
        switch (state) {
          case BankAccountCreated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Cuenta "${item.accountName}" creada')),
            );
          case BankAccountUpdated(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Cuenta "${item.accountName}" actualizada'),
              ),
            );
          case BankAccountDeleted(:final item):
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text('Cuenta "${item.accountName}" eliminada'),
              ),
            );
          case WriteBankAccountError(:final message):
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
              title: 'Cuentas Bancarias',
              subtitle:
                  'Configura cuentas receptoras para pagos con tarjeta y transferencia.',
              actions: [
                OutlinedButton.icon(
                  onPressed: () => context.go('/admin'),
                  icon: const Icon(Icons.arrow_back, size: 18),
                  label: const Text('Administración'),
                ),
                IconButton(
                  tooltip: 'Recargar',
                  onPressed: () =>
                      context.read<ReadBankAccountCubit>().getAll(),
                  icon: const Icon(Icons.refresh),
                ),
                FilledButton.icon(
                  onPressed: () => _onCreate(context),
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Nueva cuenta'),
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

  final BankAccountsViewController viewController;

  Future<void> _onEdit(BuildContext context, BankAccountInDb account) async {
    final result = await showBankAccountEditorDialog(
      context,
      initial: account,
    );
    if (result == null || !context.mounted) return;
    await context.read<WriteBankAccountCubit>().update(
      account.id,
      result.toUpdateBankAccount(),
    );
  }

  Future<void> _onDelete(BuildContext context, BankAccountInDb account) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      title: 'Eliminar cuenta bancaria',
      message:
          '¿Seguro que deseas eliminar la cuenta "${account.accountName}" (${account.bankName})?',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteBankAccountCubit>().delete(account.id);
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
                      hintText:
                          'Buscar por banco, cuenta, titular o número...',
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
          child: BlocBuilder<ReadBankAccountCubit, ReadBankAccountState>(
            builder: (context, state) {
              if (state is ReadBankAccountLoading) {
                return const Center(child: CircularProgressIndicator());
              }
              if (state is ReadBankAccountError) {
                return Padding(
                  padding: const EdgeInsets.all(24),
                  child: ErrorBanner(
                    message: state.message,
                    onRetry: () =>
                        context.read<ReadBankAccountCubit>().getAll(),
                  ),
                );
              }
              if (state is ReadBankAccountSuccess) {
                return ListenableBuilder(
                  listenable: viewController,
                  builder: (context, _) {
                    final filtered = viewController.filterAccounts(
                      state.items,
                      deletedItems: state.deletedItems,
                    );
                    if (filtered.isEmpty) {
                      return const EmptyState(
                        icon: Icons.account_balance_outlined,
                        title: 'Sin cuentas bancarias',
                        subtitle:
                            'No se encontraron cuentas con los filtros actuales.',
                      );
                    }
                    return ListView.separated(
                      padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                      itemCount: filtered.length,
                      separatorBuilder: (_, _) => const SizedBox(height: 10),
                      itemBuilder: (context, index) {
                        final account = filtered[index];
                        return _BankAccountTile(
                          account: account,
                          onEdit: () => _onEdit(context, account),
                          onDelete: () => _onDelete(context, account),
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

class _BankAccountTile extends StatelessWidget {
  const _BankAccountTile({
    required this.account,
    required this.onEdit,
    required this.onDelete,
  });

  final BankAccountInDb account;
  final VoidCallback onEdit;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final details = <String>[
      account.bankName,
      'Titular: ${account.holderName}',
      if (account.accountNumber.isNotEmpty) 'No. ${account.accountNumber}',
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
            Icons.account_balance_outlined,
            color: theme.colorScheme.onPrimaryContainer,
          ),
        ),
        title: Row(
          children: [
            Flexible(
              child: Text(
                account.accountName,
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            const SizedBox(width: 8),
            StatusBadge(
              label: account.isActive ? 'Activa' : 'Inactiva',
              color: account.isActive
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
