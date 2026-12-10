import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../config/app_theme.dart';
import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../cubits/app_session/app_session_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../../../../widgets/common/status_badge.dart';
import '../controllers/login_view_controller.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  late final LoginViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = LoginViewController();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_controller.validate()) return;
    await context.read<AppSessionCubit>().login(
      username: _controller.usernameController.text.trim(),
      password: _controller.passwordController.text,
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 420),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(28),
                child: BlocBuilder<AppSessionCubit, AppSessionState>(
                  builder: (context, sessionState) {
                    final isBusy =
                        sessionState.status == AppSessionStatus.authenticating;
                    final errorMessage = sessionState.errorMessage;
                    final isServinInactive =
                        sessionState.servinStatus?.isActive == false;

                    return ListenableBuilder(
                      listenable: _controller,
                      builder: (context, _) {
                        return Form(
                          key: _controller.formKey,
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Row(
                                children: [
                                  Container(
                                    width: 44,
                                    height: 44,
                                    decoration: BoxDecoration(
                                      color: theme.colorScheme.primaryContainer,
                                      borderRadius: BorderRadius.circular(12),
                                    ),
                                    child: Icon(
                                      Icons.event_available_rounded,
                                      color: theme.colorScheme.primary,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          'CometaBox',
                                          style: theme.textTheme.titleLarge
                                              ?.copyWith(
                                                fontWeight: FontWeight.w700,
                                              ),
                                        ),
                                        Text(
                                          'Iniciar sesión',
                                          style: theme.textTheme.bodySmall
                                              ?.copyWith(
                                                color: theme
                                                    .colorScheme
                                                    .onSurfaceVariant,
                                              ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 18),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 12,
                                  vertical: 10,
                                ),
                                decoration: BoxDecoration(
                                  color: theme.colorScheme.surfaceContainerLow,
                                  borderRadius: BorderRadius.circular(10),
                                  border: Border.all(
                                    color: theme.colorScheme.outlineVariant,
                                  ),
                                ),
                                child: Row(
                                  children: [
                                    Icon(
                                      Icons.storefront_outlined,
                                      size: 18,
                                      color: theme.colorScheme.primary,
                                    ),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Text(
                                        sessionState.servinNickname.isEmpty
                                            ? 'Servin activo'
                                            : sessionState.servinNickname,
                                        style: theme.textTheme.bodyMedium
                                            ?.copyWith(
                                              fontWeight: FontWeight.w600,
                                            ),
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ),
                                    TextButton(
                                      onPressed: isBusy
                                          ? null
                                          : () => context
                                                .read<AppSessionCubit>()
                                                .resetActivation(),
                                      child: const Text('Cambiar Servin'),
                                    ),
                                  ],
                                ),
                              ),
                              if (isServinInactive) ...[
                                const SizedBox(height: 12),
                                const Align(
                                  alignment: Alignment.centerLeft,
                                  child: StatusBadge(
                                    label: 'Servin inactivo (solo informativo)',
                                    color: ColorPalette.warning,
                                    backgroundColor:
                                        ColorPalette.warningContainer,
                                  ),
                                ),
                              ],
                              const SizedBox(height: 20),
                              TextFormField(
                                controller: _controller.usernameController,
                                enabled: !isBusy,
                                textInputAction: TextInputAction.next,
                                validator: _controller.validateUsername,
                                decoration: const InputDecoration(
                                  labelText: 'Usuario',
                                  prefixIcon: Icon(Icons.person_outline),
                                ),
                              ),
                              const SizedBox(height: 14),
                              TextFormField(
                                controller: _controller.passwordController,
                                enabled: !isBusy,
                                obscureText: _controller.obscurePassword,
                                textInputAction: TextInputAction.done,
                                validator: _controller.validatePassword,
                                onFieldSubmitted: (_) =>
                                    isBusy ? null : _submit(),
                                decoration: InputDecoration(
                                  labelText: 'Contraseña',
                                  prefixIcon: const Icon(Icons.lock_outline),
                                  suffixIcon: IconButton(
                                    onPressed: _controller.toggleObscure,
                                    icon: Icon(
                                      _controller.obscurePassword
                                          ? Icons.visibility_outlined
                                          : Icons.visibility_off_outlined,
                                    ),
                                  ),
                                ),
                              ),
                              if (errorMessage != null &&
                                  errorMessage.isNotEmpty) ...[
                                const SizedBox(height: 16),
                                ErrorBanner(message: errorMessage),
                              ],
                              const SizedBox(height: 22),
                              FilledButton(
                                onPressed: isBusy ? null : _submit,
                                child: isBusy
                                    ? const SizedBox(
                                        width: 20,
                                        height: 20,
                                        child: CircularProgressIndicator(
                                          strokeWidth: 2.2,
                                          color: Colors.white,
                                        ),
                                      )
                                    : const Text('Iniciar sesión'),
                              ),
                            ],
                          ),
                        );
                      },
                    );
                  },
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
