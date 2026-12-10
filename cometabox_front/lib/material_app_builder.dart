import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:go_router/go_router.dart';

import 'config/app_router.dart';
import 'config/app_theme.dart';
import 'config/get_it_config.dart';
import 'cubits/app_session/app_session_cubit.dart';

class MaterialAppBuilder extends StatefulWidget {
  const MaterialAppBuilder({super.key});

  @override
  State<MaterialAppBuilder> createState() => _MaterialAppBuilderState();
}

class _MaterialAppBuilderState extends State<MaterialAppBuilder> {
  late final AppSessionCubit _sessionCubit;
  late final GoRouter _router;

  @override
  void initState() {
    super.initState();
    _sessionCubit = getIt<AppSessionCubit>();
    _router = AppRouter.createRouter(_sessionCubit);
    _sessionCubit.initialize();
  }

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return BlocProvider<AppSessionCubit>.value(
      value: _sessionCubit,
      child: MaterialApp.router(
        title: 'CometaBox',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        routerConfig: _router,
      ),
    );
  }
}
