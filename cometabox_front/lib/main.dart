import 'package:flutter/material.dart';

import 'app_dependencies.dart';
import 'material_app_builder.dart';
import 'provider_container.dart';
import 'src/core/app_config_manager.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await AppConfigManager.instance.init();
  final dependencies = AppDependencies.create();

  runApp(
    ProviderContainer(
      dependencies: dependencies,
      child: const MaterialAppBuilder(),
    ),
  );
}
