import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Resultado tipado del diálogo de usuario.
class UserEditorResult {
  const UserEditorResult({
    required this.username,
    required this.fullName,
    this.password,
    this.email,
    this.phone,
    required this.role,
    required this.accessLevel,
    required this.canReceiveAppointments,
    this.telegramChatId,
    required this.isActive,
    required this.defaultBranchId,
  });

  final String username;
  final String fullName;
  final String? password;
  final String? email;
  final String? phone;
  final String role;
  final int accessLevel;
  final bool canReceiveAppointments;
  final String? telegramChatId;
  final bool isActive;
  final String defaultBranchId;

  CreateUser toCreateUser() => CreateUser(
    username: username,
    fullName: fullName,
    password: password ?? '',
    email: email,
    phone: phone,
    role: role,
    accessLevel: accessLevel,
    canReceiveAppointments: canReceiveAppointments,
    telegramChatId: telegramChatId,
    isActive: isActive,
    defaultBranchId: defaultBranchId,
  );

  UpdateUser toUpdateUser() => UpdateUser(
    username: username,
    fullName: fullName,
    password: (password != null && password!.isNotEmpty) ? password : null,
    email: email,
    phone: phone,
    role: role,
    accessLevel: accessLevel,
    canReceiveAppointments: canReceiveAppointments,
    telegramChatId: telegramChatId,
    isActive: isActive,
    defaultBranchId: defaultBranchId,
  );
}

/// Diálogo para crear o editar un usuario (patrón OKF `showXxx`).
Future<UserEditorResult?> showUserEditorDialog(
  BuildContext context, {
  UserInDb? initial,
  List<BranchInDb> branches = const [],
}) {
  return showDialog<UserEditorResult?>(
    context: context,
    builder: (_) => _UserEditorDialog(initial: initial, branches: branches),
  );
}

class _UserEditorDialog extends StatefulWidget {
  const _UserEditorDialog({this.initial, this.branches = const []});

  final UserInDb? initial;
  final List<BranchInDb> branches;

  @override
  State<_UserEditorDialog> createState() => _UserEditorDialogState();
}

class _UserEditorDialogState extends State<_UserEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _usernameController;
  late final TextEditingController _fullNameController;
  late final TextEditingController _passwordController;
  late final TextEditingController _emailController;
  late final TextEditingController _phoneController;
  late final TextEditingController _telegramController;
  late final TextEditingController _accessLevelController;
  late String _role;
  late String _defaultBranchId;
  late bool _canReceiveAppointments;
  late bool _isActive;
  bool _obscurePassword = true;

  bool get _isEditing => widget.initial != null;

  @override
  void initState() {
    super.initState();
    final initial = widget.initial;
    _usernameController = TextEditingController(text: initial?.username ?? '');
    _fullNameController = TextEditingController(text: initial?.fullName ?? '');
    _passwordController = TextEditingController();
    _emailController = TextEditingController(text: initial?.email ?? '');
    _phoneController = TextEditingController(text: initial?.phone ?? '');
    _telegramController = TextEditingController(
      text: initial?.telegramChatId ?? '',
    );
    _accessLevelController = TextEditingController(
      text: (initial?.accessLevel ?? 10).toString(),
    );
    _role = initial?.role ?? UserRole.staff;
    _canReceiveAppointments = initial?.canReceiveAppointments ?? false;
    _isActive = initial?.isActive ?? true;

    final initialBranch =
        initial?.defaultBranchId ?? AppointmentClient.defaultBranchId;
    final availableIds = widget.branches.map((b) => b.id).toSet();
    if (availableIds.isEmpty || availableIds.contains(initialBranch)) {
      _defaultBranchId = initialBranch;
    } else {
      _defaultBranchId = widget.branches.first.id;
    }
  }

  @override
  void dispose() {
    _usernameController.dispose();
    _fullNameController.dispose();
    _passwordController.dispose();
    _emailController.dispose();
    _phoneController.dispose();
    _telegramController.dispose();
    _accessLevelController.dispose();
    super.dispose();
  }

  String? _nullIfEmpty(String text) {
    final trimmed = text.trim();
    return trimmed.isEmpty ? null : trimmed;
  }

  void _submit() {
    if (!_formKey.currentState!.validate()) return;
    final accessLevel = int.tryParse(_accessLevelController.text.trim()) ?? 10;
    Navigator.of(context).pop(
      UserEditorResult(
        username: _usernameController.text.trim(),
        fullName: _fullNameController.text.trim(),
        password: _passwordController.text.isEmpty
            ? null
            : _passwordController.text,
        email: _nullIfEmpty(_emailController.text),
        phone: _nullIfEmpty(_phoneController.text),
        role: _role,
        accessLevel: accessLevel,
        canReceiveAppointments: _canReceiveAppointments,
        telegramChatId: _nullIfEmpty(_telegramController.text),
        isActive: _isActive,
        defaultBranchId: _defaultBranchId,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final activeBranches = widget.branches.where((b) => !b.isDeleted).toList();

    return AlertDialog(
      title: Text(_isEditing ? 'Editar usuario' : 'Nuevo usuario'),
      content: SizedBox(
        width: 520,
        child: SingleChildScrollView(
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _usernameController,
                        decoration: const InputDecoration(
                          labelText: 'Usuario *',
                          hintText: 'ej. jperez',
                        ),
                        textInputAction: TextInputAction.next,
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'El usuario es obligatorio';
                          }
                          return null;
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _fullNameController,
                        decoration: const InputDecoration(
                          labelText: 'Nombre completo *',
                        ),
                        textInputAction: TextInputAction.next,
                        validator: (value) {
                          if (value == null || value.trim().isEmpty) {
                            return 'El nombre completo es obligatorio';
                          }
                          return null;
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _passwordController,
                  obscureText: _obscurePassword,
                  decoration: InputDecoration(
                    labelText: _isEditing
                        ? 'Nueva contraseña (opcional)'
                        : 'Contraseña *',
                    suffixIcon: IconButton(
                      onPressed: () => setState(
                        () => _obscurePassword = !_obscurePassword,
                      ),
                      icon: Icon(
                        _obscurePassword
                            ? Icons.visibility_outlined
                            : Icons.visibility_off_outlined,
                      ),
                    ),
                  ),
                  validator: (value) {
                    if (!_isEditing && (value == null || value.isEmpty)) {
                      return 'La contraseña es obligatoria';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _role,
                        decoration: const InputDecoration(labelText: 'Rol'),
                        items: const [
                          DropdownMenuItem(
                            value: UserRole.staff,
                            child: Text('Personal (staff)'),
                          ),
                          DropdownMenuItem(
                            value: UserRole.admin,
                            child: Text('Administrador (admin)'),
                          ),
                        ],
                        onChanged: (value) {
                          if (value != null) setState(() => _role = value);
                        },
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _accessLevelController,
                        decoration: const InputDecoration(
                          labelText: 'Nivel de acceso',
                        ),
                        keyboardType: TextInputType.number,
                        inputFormatters: [
                          FilteringTextInputFormatter.digitsOnly,
                        ],
                      ),
                    ),
                  ],
                ),
                if (activeBranches.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: activeBranches.any((b) => b.id == _defaultBranchId)
                        ? _defaultBranchId
                        : activeBranches.first.id,
                    decoration: const InputDecoration(
                      labelText: 'Sucursal por defecto',
                    ),
                    items: activeBranches
                        .map(
                          (b) => DropdownMenuItem(
                            value: b.id,
                            child: Text(b.name),
                          ),
                        )
                        .toList(),
                    onChanged: (value) {
                      if (value != null) {
                        setState(() => _defaultBranchId = value);
                      }
                    },
                  ),
                ],
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _emailController,
                        decoration: const InputDecoration(labelText: 'Correo'),
                        keyboardType: TextInputType.emailAddress,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _phoneController,
                        decoration: const InputDecoration(labelText: 'Teléfono'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _telegramController,
                  decoration: const InputDecoration(
                    labelText: 'Telegram Chat ID',
                  ),
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Puede recibir citas'),
                  value: _canReceiveAppointments,
                  onChanged: (value) =>
                      setState(() => _canReceiveAppointments = value),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Usuario activo'),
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
