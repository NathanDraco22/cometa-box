import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Resultado tipado del diálogo de cuenta bancaria.
class BankAccountEditorResult {
  const BankAccountEditorResult({
    required this.bankCode,
    required this.bankName,
    required this.countryCode,
    required this.accountName,
    required this.holderName,
    required this.accountNumber,
    required this.isActive,
  });

  final String bankCode;
  final String bankName;
  final String countryCode;
  final String accountName;
  final String holderName;
  final String accountNumber;
  final bool isActive;

  CreateBankAccount toCreateBankAccount() => CreateBankAccount(
    bankCode: bankCode,
    bankName: bankName,
    countryCode: countryCode,
    accountName: accountName,
    holderName: holderName,
    accountNumber: accountNumber,
    isActive: isActive,
  );

  UpdateBankAccount toUpdateBankAccount() => UpdateBankAccount(
    bankCode: bankCode,
    bankName: bankName,
    countryCode: countryCode,
    accountName: accountName,
    holderName: holderName,
    accountNumber: accountNumber,
    isActive: isActive,
  );
}

/// Diálogo para crear o editar una cuenta bancaria (patrón OKF `showXxx`).
Future<BankAccountEditorResult?> showBankAccountEditorDialog(
  BuildContext context, {
  BankAccountInDb? initial,
}) {
  return showDialog<BankAccountEditorResult?>(
    context: context,
    builder: (_) => _BankAccountEditorDialog(initial: initial),
  );
}

class _BankAccountEditorDialog extends StatefulWidget {
  const _BankAccountEditorDialog({this.initial});

  final BankAccountInDb? initial;

  @override
  State<_BankAccountEditorDialog> createState() =>
      _BankAccountEditorDialogState();
}

class _BankAccountEditorDialogState extends State<_BankAccountEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late String _selectedCountryCode;
  late String _selectedBankCode;
  late final TextEditingController _bankNameController;
  late final TextEditingController _accountNameController;
  late final TextEditingController _holderNameController;
  late final TextEditingController _accountNumberController;
  late bool _isActive;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    final initial = widget.initial;
    final matchedBank = initial != null ? getBankByCode(initial.bankCode) : null;

    if (matchedBank != null) {
      _selectedCountryCode = matchedBank.countryCode;
      _selectedBankCode = matchedBank.code;
    } else if (initial != null &&
        countryNames.containsKey(initial.countryCode)) {
      _selectedCountryCode = initial.countryCode;
      final banksInCountry = getBanksByCountry(_selectedCountryCode);
      _selectedBankCode = banksInCountry.isNotEmpty
          ? banksInCountry.first.code
          : 'OTHER';
    } else {
      _selectedCountryCode = 'NI';
      final banksInCountry = getBanksByCountry(_selectedCountryCode);
      _selectedBankCode = banksInCountry.isNotEmpty
          ? banksInCountry.first.code
          : 'OTHER';
    }

    final initialBankInfo = getBankByCode(_selectedBankCode);
    _bankNameController = TextEditingController(
      text: initial?.bankName ?? initialBankInfo?.name ?? '',
    );
    _accountNameController = TextEditingController(
      text: initial?.accountName ?? '',
    );
    _holderNameController = TextEditingController(
      text: initial?.holderName ?? '',
    );
    _accountNumberController = TextEditingController(
      text: initial?.accountNumber ?? '',
    );
    _isActive = initial?.isActive ?? true;
  }

  @override
  void dispose() {
    _bankNameController.dispose();
    _accountNameController.dispose();
    _holderNameController.dispose();
    _accountNumberController.dispose();
    super.dispose();
  }

  void _onCountryChanged(String? countryCode) {
    if (countryCode == null || countryCode == _selectedCountryCode) return;
    final banks = getBanksByCountry(countryCode);
    final nextBank = banks.isNotEmpty ? banks.first : getBankByCode('OTHER')!;
    setState(() {
      _selectedCountryCode = countryCode;
      _selectedBankCode = nextBank.code;
      if (nextBank.code != 'OTHER') {
        _bankNameController.text = nextBank.name;
      } else {
        _bankNameController.clear();
      }
    });
  }

  void _onBankChanged(String? bankCode) {
    if (bankCode == null || bankCode == _selectedBankCode) return;
    final bank = getBankByCode(bankCode);
    setState(() {
      _selectedBankCode = bankCode;
      if (bank != null && bank.code != 'OTHER') {
        _bankNameController.text = bank.name;
      } else if (bank?.code == 'OTHER') {
        _bankNameController.clear();
      }
    });
  }

  void _submit() {
    if (!_formKey.currentState!.validate()) return;
    Navigator.of(context).pop(
      BankAccountEditorResult(
        bankCode: _selectedBankCode,
        bankName: _bankNameController.text.trim(),
        countryCode: _selectedCountryCode == 'OTHER'
            ? ''
            : _selectedCountryCode,
        accountName: _accountNameController.text.trim(),
        holderName: _holderNameController.text.trim(),
        accountNumber: _accountNumberController.text.trim(),
        isActive: _isActive,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final countryBanks = getBanksByCountry(_selectedCountryCode);

    return AlertDialog(
      title: Text(
        _isEditing ? 'Editar cuenta bancaria' : 'Nueva cuenta bancaria',
      ),
      content: SizedBox(
        width: 500,
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: _selectedCountryCode,
                  decoration: const InputDecoration(labelText: 'País'),
                  items: countryNames.entries
                      .map(
                        (e) => DropdownMenuItem(
                          value: e.key,
                          child: Text(
                            e.value.isEmpty ? 'Otro país' : e.value,
                          ),
                        ),
                      )
                      .toList(),
                  onChanged: _onCountryChanged,
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: countryBanks.any((b) => b.code == _selectedBankCode)
                      ? _selectedBankCode
                      : countryBanks.first.code,
                  decoration: const InputDecoration(
                    labelText: 'Banco (catálogo)',
                  ),
                  items: countryBanks
                      .map(
                        (bank) => DropdownMenuItem(
                          value: bank.code,
                          child: Text(bank.name),
                        ),
                      )
                      .toList(),
                  onChanged: _onBankChanged,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _bankNameController,
                  decoration: const InputDecoration(
                    labelText: 'Nombre del banco *',
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'El nombre del banco es obligatorio';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _accountNameController,
                  decoration: const InputDecoration(
                    labelText: 'Alias / Nombre de la cuenta *',
                    hintText: 'Ej. Cuenta Corriente C\$',
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'El nombre de la cuenta es obligatorio';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _holderNameController,
                  decoration: const InputDecoration(
                    labelText: 'Titular *',
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'El titular es obligatorio';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _accountNumberController,
                  decoration: const InputDecoration(
                    labelText: 'Número de cuenta',
                  ),
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Cuenta activa'),
                  value: _isActive,
                  onChanged: (value) => setState(() => _isActive = value),
                ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: _submit,
          child: Text(_isEditing ? 'Guardar cambios' : 'Crear'),
        ),
      ],
    );
  }
}
