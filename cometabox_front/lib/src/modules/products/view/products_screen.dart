import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';

import '../../../../config/app_theme.dart';
import '../../../../config/get_it_config.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../widgets/common/empty_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../../../../widgets/common/search_field_debounced.dart';
import '../../../../widgets/common/status_badge.dart';
import '../../../../widgets/dialogs/confirm_delete_dialog.dart';
import '../controllers/products_view_controller.dart';
import '../dialogs/adjust_stock_dialog.dart';
import '../dialogs/product_editor_dialog.dart';

/// Pantalla principal del módulo de Productos e Inventario (patrón OKF
/// `screen_structure.md`).
class ProductsScreen extends StatelessWidget {
  const ProductsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(
          create: (ctx) =>
              ReadProductCubit(RepositoryProvider.of<ProductsRepository>(ctx))
                ..getAll(),
        ),
        BlocProvider(
          create: (ctx) =>
              WriteProductCubit(RepositoryProvider.of<ProductsRepository>(ctx)),
        ),
        BlocProvider(
          create: (ctx) => ReadProductMovementCubit(
            RepositoryProvider.of<ProductMovementsRepository>(ctx),
          )..getAll(),
        ),
      ],
      child: const _ProductsRootScaffold(),
    );
  }
}

class _ProductsRootScaffold extends StatefulWidget {
  const _ProductsRootScaffold();

  @override
  State<_ProductsRootScaffold> createState() => _ProductsRootScaffoldState();
}

class _ProductsRootScaffoldState extends State<_ProductsRootScaffold> {
  late final ProductsViewController _viewController;

  @override
  void initState() {
    super.initState();
    _viewController = ProductsViewController();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  void _reloadCatalog() {
    final readCubit = context.read<ReadProductCubit>();
    if (_viewController.searchQuery.isNotEmpty) {
      readCubit.search(
        _viewController.searchQuery,
        productType: _viewController.selectedType?.apiValue,
      );
    } else {
      readCubit.getAll(params: _viewController.toQueryParams());
    }
  }

  void _reloadMovements() {
    context.read<ReadProductMovementCubit>().getAll();
  }

  @override
  Widget build(BuildContext context) {
    final sessionState = getIt<AppSessionCubit>().state;
    final branchName =
        sessionState.currentBranch?.name ?? sessionState.currentBranchId;

    return BlocListener<WriteProductCubit, WriteProductState>(
      listener: (context, state) {
        final messenger = ScaffoldMessenger.of(context);
        switch (state) {
          case ProductCreated(:final item):
            messenger.showSnackBar(
              SnackBar(content: Text('${item.name} creado')),
            );
            _reloadMovements();
          case ProductUpdated(:final item):
            messenger.showSnackBar(
              SnackBar(content: Text('${item.name} actualizado')),
            );
            _reloadMovements();
          case ProductDeleted(:final item):
            messenger.showSnackBar(
              SnackBar(content: Text('${item.name} eliminado')),
            );
          case WriteProductError(:final message):
            messenger.showSnackBar(
              SnackBar(
                content: Text('Error: $message'),
                backgroundColor: Theme.of(context).colorScheme.error,
              ),
            );
          default:
        }
      },
      child: DefaultTabController(
        length: 2,
        child: Scaffold(
          body: Column(
            children: [
              PageHeader(
                title: 'Productos e Inventario',
                subtitle: 'Sucursal activa: $branchName',
                actions: [
                  OutlinedButton.icon(
                    onPressed: () {
                      _reloadCatalog();
                      _reloadMovements();
                    },
                    icon: const Icon(Icons.refresh, size: 18),
                    label: const Text('Actualizar'),
                  ),
                  FilledButton.icon(
                    onPressed: () => showProductEditorDialog(context),
                    icon: const Icon(Icons.add, size: 18),
                    label: const Text('Nuevo producto'),
                  ),
                ],
              ),
              Container(
                color: Theme.of(context).colorScheme.surfaceContainerLowest,
                child: const TabBar(
                  tabs: [
                    Tab(text: 'Catálogo'),
                    Tab(text: 'Movimientos'),
                  ],
                ),
              ),
              const Divider(height: 1),
              Expanded(
                child: TabBarView(
                  children: [
                    _CatalogTab(
                      viewController: _viewController,
                      onQueryChanged: _reloadCatalog,
                    ),
                    _MovementsTab(onRetry: _reloadMovements),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _CatalogTab extends StatelessWidget {
  const _CatalogTab({
    required this.viewController,
    required this.onQueryChanged,
  });

  final ProductsViewController viewController;
  final VoidCallback onQueryChanged;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 12),
          child: ListenableBuilder(
            listenable: viewController,
            builder: (context, _) {
              return Wrap(
                spacing: 12,
                runSpacing: 12,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  SizedBox(
                    width: 340,
                    child: SearchFieldDebounced(
                      controller: viewController.searchController,
                      hintText: 'Buscar por nombre o código...',
                      onChanged: (value) {
                        viewController.setSearchQuery(value);
                        onQueryChanged();
                      },
                    ),
                  ),
                  SizedBox(
                    width: 210,
                    child: DropdownButtonFormField<ProductType?>(
                      initialValue: viewController.selectedType,
                      decoration: const InputDecoration(labelText: 'Tipo'),
                      items: const [
                        DropdownMenuItem(value: null, child: Text('Todos')),
                        DropdownMenuItem(
                          value: ProductType.item,
                          child: Text('Producto'),
                        ),
                        DropdownMenuItem(
                          value: ProductType.service,
                          child: Text('Servicio'),
                        ),
                        DropdownMenuItem(
                          value: ProductType.nonInventory,
                          child: Text('No inventariable'),
                        ),
                      ],
                      onChanged: (value) {
                        viewController.setSelectedType(value);
                        onQueryChanged();
                      },
                    ),
                  ),
                  SizedBox(
                    width: 180,
                    child: DropdownButtonFormField<bool?>(
                      initialValue: viewController.isActiveFilter,
                      decoration: const InputDecoration(labelText: 'Estado'),
                      items: const [
                        DropdownMenuItem(value: null, child: Text('Todos')),
                        DropdownMenuItem(value: true, child: Text('Activos')),
                        DropdownMenuItem(
                          value: false,
                          child: Text('Inactivos'),
                        ),
                      ],
                      onChanged: (value) {
                        viewController.setIsActiveFilter(value);
                        onQueryChanged();
                      },
                    ),
                  ),
                ],
              );
            },
          ),
        ),
        Expanded(
          child: BlocBuilder<ReadProductCubit, ReadProductState>(
            builder: (context, state) {
              return switch (state) {
                ReadProductInitial() || ReadProductLoading() => const Center(
                  child: CircularProgressIndicator(),
                ),
                ReadProductError(:final message) => Padding(
                  padding: const EdgeInsets.all(24),
                  child: ErrorBanner(message: message, onRetry: onQueryChanged),
                ),
                ReadProductSuccess(:final items, :final deletedItems) =>
                  _CatalogList(
                    items: _filterVisibleItems(items, deletedItems),
                    isRefreshing: state is ReadProductRefreshing,
                  ),
              };
            },
          ),
        ),
      ],
    );
  }

  List<ProductInDb> _filterVisibleItems(
    List<ProductInDb> items,
    List<ProductInDb> deletedItems,
  ) {
    final deletedIds = deletedItems.map((e) => e.id).toSet();
    final activeFilter = viewController.isActiveFilter;
    return items.where((item) {
      if (deletedIds.contains(item.id)) return false;
      if (activeFilter != null && item.isActive != activeFilter) return false;
      return true;
    }).toList();
  }
}

class _CatalogList extends StatelessWidget {
  const _CatalogList({required this.items, required this.isRefreshing});

  final List<ProductInDb> items;
  final bool isRefreshing;

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) {
      return const EmptyState(
        icon: Icons.inventory_2_outlined,
        title: 'No hay productos para mostrar',
        subtitle:
            'Crea un producto nuevo o ajusta los filtros de búsqueda actuales.',
      );
    }

    return Column(
      children: [
        if (isRefreshing) const LinearProgressIndicator(minHeight: 2),
        Expanded(
          child: ListView.separated(
            padding: const EdgeInsets.fromLTRB(24, 4, 24, 24),
            itemCount: items.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (context, index) => _ProductCard(product: items[index]),
          ),
        ),
      ],
    );
  }
}

class _ProductCard extends StatelessWidget {
  const _ProductCard({required this.product});

  final ProductInDb product;

  static String _formatCents(int cents) {
    return '\$${(cents / 100).toStringAsFixed(2)}';
  }

  static (String label, Color color) _typeBadge(ProductType type) {
    return switch (type) {
      ProductType.item => ('Producto', ColorPalette.primary),
      ProductType.service => ('Servicio', ColorPalette.success),
      ProductType.nonInventory => ('No inventariable', ColorPalette.warning),
    };
  }

  Future<void> _confirmDelete(BuildContext context) async {
    final confirmed = await showConfirmDeleteDialog(
      context,
      message:
          '¿Deseas eliminar "${product.name}"? Esta acción realizará un borrado lógico.',
    );
    if (!confirmed || !context.mounted) return;
    await context.read<WriteProductCubit>().delete(product.id);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final (typeLabel, typeColor) = _typeBadge(product.productType);
    final account = product.account;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            product.name,
                            style: theme.textTheme.titleMedium?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          StatusBadge(label: typeLabel, color: typeColor),
                          StatusBadge(
                            label: product.isActive ? 'Activo' : 'Inactivo',
                            color: product.isActive
                                ? ColorPalette.success
                                : ColorPalette.secondary,
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Código: ${product.displayCode}'
                        '${product.description != null && product.description!.isNotEmpty ? ' · ${product.description}' : ''}',
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    if (product.tracksInventory)
                      OutlinedButton.icon(
                        onPressed: () =>
                            showAdjustStockDialog(context, product),
                        icon: const Icon(Icons.exposure, size: 18),
                        label: const Text('Ajustar Stock'),
                      ),
                    OutlinedButton.icon(
                      onPressed: () =>
                          showProductEditorDialog(context, initial: product),
                      icon: const Icon(Icons.edit_outlined, size: 18),
                      label: const Text('Editar'),
                    ),
                    IconButton(
                      tooltip: 'Eliminar',
                      color: theme.colorScheme.error,
                      onPressed: () => _confirmDelete(context),
                      icon: const Icon(Icons.delete_outline),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 12),
            const Divider(),
            const SizedBox(height: 10),
            Wrap(
              spacing: 24,
              runSpacing: 8,
              children: [
                _MetricChip(
                  label: 'Stock sucursal',
                  value: product.tracksInventory
                      ? '${account.quantity} ${product.unitName}'
                      : 'No aplica',
                  highlight: product.tracksInventory && account.quantity <= 0,
                ),
                _MetricChip(label: 'Costo', value: _formatCents(account.cost)),
                _MetricChip(
                  label: 'Precio 1',
                  value: _formatCents(account.price1),
                ),
                _MetricChip(
                  label: 'Precio 2',
                  value: _formatCents(account.price2),
                ),
                _MetricChip(
                  label: 'Precio 3',
                  value: _formatCents(account.price3),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _MetricChip extends StatelessWidget {
  const _MetricChip({
    required this.label,
    required this.value,
    this.highlight = false,
  });

  final String label;
  final String value;
  final bool highlight;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          label,
          style: theme.textTheme.labelSmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          value,
          style: theme.textTheme.bodyMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: highlight
                ? theme.colorScheme.error
                : theme.colorScheme.onSurface,
          ),
        ),
      ],
    );
  }
}

class _MovementsTab extends StatelessWidget {
  const _MovementsTab({required this.onRetry});

  final VoidCallback onRetry;

  static final DateFormat _dateFormat = DateFormat('dd/MM/yyyy HH:mm');

  static String _subTypeLabel(ProductMovementSubType subType) {
    return switch (subType) {
      ProductMovementSubType.add => 'Ajuste manual (+)',
      ProductMovementSubType.remove => 'Ajuste manual (-)',
      ProductMovementSubType.invoice => 'Factura',
      ProductMovementSubType.invoiceCancellation => 'Anulación de factura',
      ProductMovementSubType.devolution => 'Devolución',
      ProductMovementSubType.devolutionCancellation =>
        'Anulación de devolución',
    };
  }

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ReadProductMovementCubit, ReadProductMovementState>(
      builder: (context, state) {
        return switch (state) {
          ReadProductMovementInitial() ||
          ReadProductMovementLoading() => const Center(
            child: CircularProgressIndicator(),
          ),
          ReadProductMovementError(:final message) => Padding(
            padding: const EdgeInsets.all(24),
            child: ErrorBanner(message: message, onRetry: onRetry),
          ),
          ReadProductMovementSuccess(:final items) =>
            items.isEmpty
                ? const EmptyState(
                    icon: Icons.swap_vert,
                    title: 'Sin movimientos registrados',
                    subtitle:
                        'Los ajustes manuales, facturas y devoluciones aparecerán aquí.',
                  )
                : Column(
                    children: [
                      if (state is ReadProductMovementRefreshing)
                        const LinearProgressIndicator(minHeight: 2),
                      Expanded(
                        child: ListView.separated(
                          padding: const EdgeInsets.all(24),
                          itemCount: items.length,
                          separatorBuilder: (_, _) =>
                              const SizedBox(height: 10),
                          itemBuilder: (context, index) {
                            final movement = items[index];
                            final isIn =
                                movement.type == ProductMovementType.movementIn;
                            final color = isIn
                                ? ColorPalette.success
                                : ColorPalette.warning;
                            final signedQty = isIn
                                ? '+${movement.quantity}'
                                : '-${movement.quantity}';
                            final dateText = movement.createdAt > 0
                                ? _dateFormat.format(
                                    DateTime.fromMillisecondsSinceEpoch(
                                      movement.createdAt,
                                    ),
                                  )
                                : '-';

                            return Card(
                              child: ListTile(
                                contentPadding: const EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 8,
                                ),
                                title: Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        movement.productName.isEmpty
                                            ? movement.productId
                                            : movement.productName,
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleSmall
                                            ?.copyWith(
                                              fontWeight: FontWeight.w600,
                                            ),
                                      ),
                                    ),
                                    StatusBadge(
                                      label: isIn ? 'Entrada' : 'Salida',
                                      color: color,
                                    ),
                                  ],
                                ),
                                subtitle: Padding(
                                  padding: const EdgeInsets.only(top: 6),
                                  child: Text(
                                    '${_subTypeLabel(movement.subType)}'
                                    '${movement.documentId != null && movement.documentId!.isNotEmpty ? ' · Doc: ${movement.documentId}' : ''}'
                                    ' · $dateText',
                                  ),
                                ),
                                trailing: Text(
                                  signedQty,
                                  style: Theme.of(context).textTheme.titleMedium
                                      ?.copyWith(
                                        fontWeight: FontWeight.w700,
                                        color: color,
                                      ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
        };
      },
    );
  }
}
