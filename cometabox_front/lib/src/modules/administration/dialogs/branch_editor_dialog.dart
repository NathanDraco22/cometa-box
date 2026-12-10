import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';

/// Resultado tipado del diálogo de sucursal.
class BranchEditorResult {
  const BranchEditorResult({
    required this.name,
    required this.idCard,
    required this.address,
    required this.email,
    required this.phone,
    required this.description,
    required this.isActive,
  });

  final String name;
  final String idCard;
  final String address;
  final String email;
  final String phone;
  final String description;
  final bool isActive;

  CreateBranch toCreateBranch() => CreateBranch(
    name: name,
    idCard: idCard,
    address: address,
    email: email,
    phone: phone,
    description: description,
    isActive: isActive,
  );

  UpdateBranch toUpdateBranch() => UpdateBranch(
    name: name,
    idCard: idCard,
    address: address,
    email: email,
    phone: phone,
    description: description,
    isActive: isActive,
  );
}

/// Diálogo para crear o editar una sucursal (patrón OKF `showXxx`).
Future<BranchEditorResult?> showBranchEditorDialog(
  BuildContext context, {
  BranchInDb? initial,
}) {
  return showDialog<BranchEditorResult?>(
    context: context,
    builder: (_) => _BranchEditorDialog(initial: initial),
  );
}

class _BranchEditorDialog extends StatefulWidget {
  const _BranchEditorDialog({this.initial});

  final BranchInDb? initial;

  @override
  State<_BranchEditorDialog> createState() => _BranchEditorDialogState();
}

class _BranchEditorDialogState extends State<_BranchEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _nameController;
  late final TextEditingController _idCardController;
  late final TextEditingController _phoneController;
  late final TextEditingController _emailController;
  late final TextEditingController _addressController;
  late final TextEditingController _descriptionController;
  late bool _isActive;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    final initial = widget.initial;
    _nameController = TextEditingController(text: initial?.name ?? '');
    _idCardController = TextEditingController(text: initial?.idCard ?? '');
    _phoneController = TextEditingController(text: initial?.phone ?? '');
    _emailController = TextEditingController(text: initial?.email ?? '');
    _addressController = TextEditingController(text: initial?.address ?? '');
    _descriptionController = TextEditingController(
      text: initial?.description ?? '',
    );
    _isActive = initial?.isActive ?? true;
  }

  @override
  void dispose() {
    _nameController.dispose();
    _idCardController.dispose();
    _phoneController.dispose();
    _emailController.dispose();
    _addressController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  void _submit() {
    if (!_formKey.currentState!.validate()) return;
    Navigator.of(context).pop(
      BranchEditorResult(
        name: _nameController.text.trim(),
        idCard: _idCardController.text.trim(),
        address: _addressController.text.trim(),
        email: _emailController.text.trim(),
        phone: _phoneController.text.trim(),
        description: _descriptionController.text.trim(),
        isActive: _isActive,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(_isEditing ? 'Editar sucursal' : 'Nueva sucursal'),
      content: SizedBox(
        width: 480,
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextFormField(
                  controller: _nameController,
                  decoration: const InputDecoration(
                    labelText: 'Nombre *',
                    hintText: 'Ej. Sucursal Central',
                  ),
                  textInputAction: TextInputAction.next,
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'El nombre es obligatorio';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _idCardController,
                        decoration: const InputDecoration(
                          labelText: 'RUC / Cédula',
                        ),
                        textInputAction: TextInputAction.next,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _phoneController,
                        decoration: const InputDecoration(
                          labelText: 'Teléfono',
                        ),
                        textInputAction: TextInputAction.next,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _emailController,
                  decoration: const InputDecoration(
                    labelText: 'Correo electrónico',
                  ),
                  keyboardType: TextInputType.emailAddress,
                  textInputAction: TextInputAction.next,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _addressController,
                  decoration: const InputDecoration(labelText: 'Dirección'),
                  maxLines: 2,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _descriptionController,
                  decoration: const InputDecoration(labelText: 'Descripción'),
                  maxLines: 2,
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Sucursal activa'),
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
