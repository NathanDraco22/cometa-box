import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../../cubits/app_session/app_session_cubit.dart';
import '../../../../cubits/app_session/app_session_state.dart';
import '../../../../widgets/common/error_banner.dart';
import '../controllers/activation_view_controller.dart';

class ActivationScreen extends StatefulWidget {
  const ActivationScreen({super.key});

  @override
  State<ActivationScreen> createState() => _ActivationScreenState();
}

class _ActivationScreenState extends State<ActivationScreen> {
  late final ActivationViewController _controller;

  @override
  void initState() {
    super.initState();
    final sessionState = context.read<AppSessionCubit>().state;
    _controller = ActivationViewController(
      initialBaseUrl: sessionState.baseUrl,
      initialNickname: sessionState.servinNickname,
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_controller.validate()) return;
    _controller.setSubmitting(true);
    try {
      await context.read<AppSessionCubit>().activateServin(
        baseUrl: _controller.normalizedBaseUrl,
        nickname: _controller.normalizedNickname,
      );
    } finally {
      if (mounted) {
        _controller.setSubmitting(false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(28),
                child: BlocBuilder<AppSessionCubit, AppSessionState>(
                  builder: (context, sessionState) {
                    return ListenableBuilder(
                      listenable: _controller,
                      builder: (context, _) {
                        final isBusy =
                            _controller.isSubmitting ||
                            sessionState.status ==
                                AppSessionStatus.authenticating;
                        final errorMessage = sessionState.errorMessage;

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
                                          'Activación de Servin',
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
                              const SizedBox(height: 24),
                              TextFormField(
                                controller: _controller.baseUrlController,
                                enabled: !isBusy,
                                keyboardType: TextInputType.url,
                                textInputAction: TextInputAction.next,
                                validator: _controller.validateBaseUrl,
                                decoration: const InputDecoration(
                                  labelText: 'URL del servidor',
                                  hintText: 'https://api.cometabox.com',
                                  prefixIcon: Icon(Icons.dns_outlined),
                                ),
                              ),
                              const SizedBox(height: 16),
                              TextFormField(
                                controller: _controller.nicknameController,
                                enabled: !isBusy,
                                textInputAction: TextInputAction.done,
                                validator: _controller.validateNickname,
                                onFieldSubmitted: (_) =>
                                    isBusy ? null : _submit(),
                                decoration: const InputDecoration(
                                  labelText: 'Nickname del Servin',
                                  hintText: 'mi-empresa',
                                  prefixIcon: Icon(Icons.storefront_outlined),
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
                                    : const Text('Activar Servin'),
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
