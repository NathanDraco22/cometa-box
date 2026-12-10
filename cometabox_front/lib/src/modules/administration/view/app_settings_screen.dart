import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import '../../../../config/get_it_config.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/page_header.dart';
import '../controllers/app_settings_view_controller.dart';

class AppSettingsScreen extends StatefulWidget {
  const AppSettingsScreen({super.key});

  @override
  State<AppSettingsScreen> createState() => _AppSettingsScreenState();
}

class _AppSettingsScreenState extends State<AppSettingsScreen> {
  late final AppSettingsViewController _viewController;
  late final AppSettingsCubit _settingsCubit;

  @override
  void initState() {
    super.initState();
    _viewController = AppSettingsViewController();
    _settingsCubit = getIt<AppSettingsCubit>();
    final existing = _settingsCubit.currentSettings;
    if (existing != null) {
      _viewController.loadFromModel(existing);
    }
    _settingsCubit.load();
  }

  @override
  void dispose() {
    _viewController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return BlocProvider.value(
      value: _settingsCubit,
      child: _RootScaffold(viewController: _viewController),
    );
  }
}

class _RootScaffold extends StatefulWidget {
  const _RootScaffold({required this.viewController});

  final AppSettingsViewController viewController;

  @override
  State<_RootScaffold> createState() => _RootScaffoldState();
}

class _RootScaffoldState extends State<_RootScaffold> {
  final _formKey = GlobalKey<FormState>();

  Future<void> _save() async {
    if (!_formKey.currentState!.validate()) return;
    final cubit = context.read<AppSettingsCubit>();
    final ok = await cubit.update(widget.viewController.toUpdateAppSetting());
    if (!mounted) return;
    if (ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Configuración guardada correctamente')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<AppSettingsCubit, AppSettingsState>(
      listener: (context, state) {
        if (state is AppSettingsLoaded) {
          widget.viewController.loadFromModel(state.settings);
        } else if (state is AppSettingsError) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(state.message),
              backgroundColor: Theme.of(context).colorScheme.error,
            ),
          );
        }
      },
      builder: (context, state) {
        final isSaving = state is AppSettingsSaving;
        return Scaffold(
          body: Column(
            children: [
              PageHeader(
                title: 'Configuración General',
                subtitle:
                    'Módulos activos, monedas, impuestos, etiquetas de precio y Telegram.',
                actions: [
                  OutlinedButton.icon(
                    onPressed: () => context.go('/admin'),
                    icon: const Icon(Icons.arrow_back, size: 18),
                    label: const Text('Administración'),
                  ),
                  IconButton(
                    tooltip: 'Recargar',
                    onPressed: isSaving
                        ? null
                        : () => context.read<AppSettingsCubit>().load(),
                    icon: const Icon(Icons.refresh),
                  ),
                  FilledButton.icon(
                    onPressed: isSaving ? null : _save,
                    icon: isSaving
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.save_outlined, size: 18),
                    label: Text(isSaving ? 'Guardando...' : 'Guardar'),
                  ),
                ],
              ),
              Expanded(
                child: _Body(
                  state: state,
                  formKey: _formKey,
                  viewController: widget.viewController,
                ),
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
    required this.state,
    required this.formKey,
    required this.viewController,
  });

  final AppSettingsState state;
  final GlobalKey<FormState> formKey;
  final AppSettingsViewController viewController;

  @override
  Widget build(BuildContext context) {
    if (state is AppSettingsLoading && !viewController.initialized) {
      return const Center(child: CircularProgressIndicator());
    }

    if (state is AppSettingsError && !viewController.initialized) {
      final errState = state as AppSettingsError;
      return Padding(
        padding: const EdgeInsets.all(24),
        child: ErrorBanner(
          message: errState.message,
          onRetry: () => context.read<AppSettingsCubit>().load(),
        ),
      );
    }

    return ListenableBuilder(
      listenable: viewController,
      builder: (context, _) {
        return SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 920),
              child: Form(
                key: formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _SettingsSection(
                      title: 'Módulos y Facturación',
                      subtitle:
                          'Habilita o deshabilita módulos y reglas operativas del negocio.',
                      children: [
                        SwitchListTile(
                          title: const Text('Módulo de Productos e Inventario'),
                          subtitle: const Text(
                            'Control de catálogo, existencias y movimientos de stock.',
                          ),
                          value: viewController.enableProductsModule,
                          onChanged: viewController.setEnableProductsModule,
                        ),
                        SwitchListTile(
                          title: const Text('Módulo de Facturación'),
                          subtitle: const Text(
                            'Emisión de facturas, recibos, devoluciones y caja.',
                          ),
                          value: viewController.enableBillingModule,
                          onChanged: viewController.setEnableBillingModule,
                        ),
                        SwitchListTile(
                          title: const Text('Permitir stock negativo'),
                          value: viewController.allowNegativeStock,
                          onChanged: viewController.setAllowNegativeStock,
                        ),
                        SwitchListTile(
                          title: const Text('Pagos mixtos'),
                          value: viewController.useMixedPayments,
                          onChanged: viewController.setUseMixedPayments,
                        ),
                        SwitchListTile(
                          title: const Text('Cuentas bancarias en pagos'),
                          subtitle: const Text(
                            'Exige seleccionar cuenta bancaria en tarjeta/transferencia.',
                          ),
                          value: viewController.useBankAccounts,
                          onChanged: viewController.setUseBankAccounts,
                        ),
                        SwitchListTile(
                          title: const Text('Habilitar descuentos'),
                          value: viewController.useDiscounts,
                          onChanged: viewController.setUseDiscounts,
                        ),
                        SwitchListTile(
                          title: const Text('Calcular vuelto en abonos'),
                          value: viewController.useAbonoReceivedAmount,
                          onChanged: viewController.setUseAbonoReceivedAmount,
                        ),
                        SwitchListTile(
                          title: const Text('Redondear totales de factura'),
                          value: viewController.roundUpInvoiceTotals,
                          onChanged: viewController.setRoundUpInvoiceTotals,
                        ),
                        SwitchListTile(
                          title: const Text(
                            'Solicitudes de anulación de facturas',
                          ),
                          value: viewController.useInvoiceCancellations,
                          onChanged: viewController.setUseInvoiceCancellations,
                        ),
                        SwitchListTile(
                          title: const Text(
                            'Solicitudes de anulación de recibos',
                          ),
                          value: viewController.useReceiptCancellations,
                          onChanged: viewController.setUseReceiptCancellations,
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    _SettingsSection(
                      title: 'Monedas y Tipo de Cambio',
                      subtitle:
                          'Define la moneda principal, secundaria y tasa de conversión.',
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: DropdownButtonFormField<AppCurrency>(
                                initialValue: viewController.currency,
                                decoration: const InputDecoration(
                                  labelText: 'Moneda principal',
                                ),
                                items: AppCurrency.values
                                    .map(
                                      (c) => DropdownMenuItem(
                                        value: c,
                                        child: Text(
                                          '${c.code} - ${c.displayName}',
                                        ),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (val) {
                                  if (val != null) {
                                    viewController.setCurrency(val);
                                  }
                                },
                              ),
                            ),
                            const SizedBox(width: 12),
                            SizedBox(
                              width: 150,
                              child: TextFormField(
                                controller:
                                    viewController.currencySymbolController,
                                decoration: const InputDecoration(
                                  labelText: 'Símbolo',
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: DropdownButtonFormField<AppCurrency>(
                                initialValue: viewController.secondaryCurrency,
                                decoration: const InputDecoration(
                                  labelText: 'Moneda secundaria',
                                ),
                                items: AppCurrency.values
                                    .map(
                                      (c) => DropdownMenuItem(
                                        value: c,
                                        child: Text(
                                          '${c.code} - ${c.displayName}',
                                        ),
                                      ),
                                    )
                                    .toList(),
                                onChanged: (val) {
                                  if (val != null) {
                                    viewController.setSecondaryCurrency(val);
                                  }
                                },
                              ),
                            ),
                            const SizedBox(width: 12),
                            SizedBox(
                              width: 150,
                              child: TextFormField(
                                controller: viewController
                                    .secondaryCurrencySymbolController,
                                decoration: const InputDecoration(
                                  labelText: 'Símbolo sec.',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            SizedBox(
                              width: 180,
                              child: TextFormField(
                                controller:
                                    viewController.exchangeRateController,
                                decoration: const InputDecoration(
                                  labelText: 'Tipo de cambio',
                                ),
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                inputFormatters: [
                                  FilteringTextInputFormatter.allow(
                                    RegExp(r'^\d*\.?\d*'),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        SwitchListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text(
                            'Mostrar total de factura en moneda secundaria',
                          ),
                          value:
                              viewController.showInvoiceTotalInSecondaryCurrency,
                          onChanged: viewController
                              .setShowInvoiceTotalInSecondaryCurrency,
                        ),
                        SwitchListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text(
                            'Permitir pagos en moneda secundaria',
                          ),
                          value: viewController.allowSecondaryCurrencyPayment,
                          onChanged:
                              viewController.setAllowSecondaryCurrencyPayment,
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    _SettingsSection(
                      title: 'Impuestos',
                      subtitle:
                          'Etiquetas fiscales y porcentaje de impuesto aplicado.',
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: viewController.taxIdLabelController,
                                decoration: const InputDecoration(
                                  labelText: 'Etiqueta ID fiscal (ej. RUC)',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: TextFormField(
                                controller: viewController.taxNameController,
                                decoration: const InputDecoration(
                                  labelText: 'Nombre del impuesto (ej. IVA)',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            SizedBox(
                              width: 160,
                              child: TextFormField(
                                controller: viewController.taxRateController,
                                decoration: const InputDecoration(
                                  labelText: 'Tasa (%)',
                                ),
                                keyboardType:
                                    const TextInputType.numberWithOptions(
                                      decimal: true,
                                    ),
                                inputFormatters: [
                                  FilteringTextInputFormatter.allow(
                                    RegExp(r'^\d*\.?\d*'),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    _SettingsSection(
                      title: 'Etiquetas de Precio',
                      subtitle:
                          'Nombres visibles para los 3 niveles de precio (máximo ${PriceLabelsSettings.maxLength} caracteres).',
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: viewController.price1Controller,
                                maxLength: PriceLabelsSettings.maxLength,
                                decoration: const InputDecoration(
                                  labelText: 'Precio 1',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: TextFormField(
                                controller: viewController.price2Controller,
                                maxLength: PriceLabelsSettings.maxLength,
                                decoration: const InputDecoration(
                                  labelText: 'Precio 2',
                                ),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: TextFormField(
                                controller: viewController.price3Controller,
                                maxLength: PriceLabelsSettings.maxLength,
                                decoration: const InputDecoration(
                                  labelText: 'Precio 3',
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    _SettingsSection(
                      title: 'Notificaciones y Marca',
                      subtitle:
                          'Canal general de Telegram y URL del logotipo de la empresa.',
                      children: [
                        TextFormField(
                          controller: viewController.generalChatIdController,
                          decoration: const InputDecoration(
                            labelText: 'Telegram generalChatId',
                            hintText: 'Ej. -1001234567890',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: viewController.companyLogoUrlController,
                          decoration: const InputDecoration(
                            labelText: 'URL del logotipo',
                            hintText: 'https://...',
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class _SettingsSection extends StatelessWidget {
  const _SettingsSection({
    required this.title,
    this.subtitle,
    required this.children,
  });

  final String title;
  final String? subtitle;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            if (subtitle != null && subtitle!.isNotEmpty) ...[
              const SizedBox(height: 2),
              Text(
                subtitle!,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ],
            const SizedBox(height: 16),
            ...children,
          ],
        ),
      ),
    );
  }
}
