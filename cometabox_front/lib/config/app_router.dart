import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../cubits/app_session/app_session_cubit.dart';
import '../cubits/app_session/app_session_state.dart';
import '../src/modules/activation/view/activation_screen.dart';
import '../src/modules/administration/view/administration_screen.dart';
import '../src/modules/administration/view/app_settings_screen.dart';
import '../src/modules/administration/view/bank_accounts_screen.dart';
import '../src/modules/administration/view/branches_screen.dart';
import '../src/modules/administration/view/users_screen.dart';
import '../src/modules/appointment_requests/view/appointment_requests_screen.dart';
import '../src/modules/appointments/view/appointments_screen.dart';
import '../src/modules/auth/view/login_screen.dart';
import '../src/modules/cash_movements/view/cash_movements_screen.dart';
import '../src/modules/clients/view/clients_screen.dart';
import '../src/modules/dashboard/view/dashboard_screen.dart';
import '../src/modules/devolutions/view/devolutions_screen.dart';
import '../src/modules/home_menu/home_menus_view.dart';
import '../src/modules/invoices/view/invoices_screen.dart';
import '../src/modules/products/view/products_screen.dart';
import '../src/modules/receipts/view/receipts_screen.dart';
import '../src/modules/splash/view/splash_screen.dart';

class GoRouterRefreshStream extends ChangeNotifier {
  GoRouterRefreshStream(Stream<dynamic> stream) {
    notifyListeners();
    _subscription = stream.asBroadcastStream().listen((_) => notifyListeners());
  }

  late final StreamSubscription<dynamic> _subscription;

  @override
  void dispose() {
    _subscription.cancel();
    super.dispose();
  }
}

class AppRouter {
  AppRouter._();

  static const String splash = '/splash';
  static const String activation = '/activation';
  static const String login = '/login';

  static const String dashboard = '/';
  static const String appointments = '/appointments';
  static const String appointmentRequests = '/appointment-requests';
  static const String clients = '/clients';
  static const String products = '/products';
  static const String invoices = '/invoices';
  static const String receipts = '/receipts';
  static const String devolutions = '/devolutions';
  static const String cashMovements = '/cash-movements';
  static const String administration = '/admin';
  static const String adminBranches = '/admin/branches';
  static const String adminUsers = '/admin/users';
  static const String adminBankAccounts = '/admin/bank-accounts';
  static const String adminAppSettings = '/admin/settings';

  static String? _lastKnownLocation;
  static String? get lastKnownLocation => _lastKnownLocation;

  static GoRouter createRouter(
    AppSessionCubit sessionCubit, {
    String? initialLocation,
  }) {
    final rootNavigatorKey = GlobalKey<NavigatorState>();
    final dashboardKey = GlobalKey<NavigatorState>(debugLabel: 'dashboard');
    final appointmentsKey = GlobalKey<NavigatorState>(
      debugLabel: 'appointments',
    );
    final requestsKey = GlobalKey<NavigatorState>(debugLabel: 'requests');
    final clientsKey = GlobalKey<NavigatorState>(debugLabel: 'clients');
    final productsKey = GlobalKey<NavigatorState>(debugLabel: 'products');
    final invoicesKey = GlobalKey<NavigatorState>(debugLabel: 'invoices');
    final receiptsKey = GlobalKey<NavigatorState>(debugLabel: 'receipts');
    final devolutionsKey = GlobalKey<NavigatorState>(debugLabel: 'devolutions');
    final cashMovementsKey = GlobalKey<NavigatorState>(
      debugLabel: 'cashMovements',
    );
    final adminKey = GlobalKey<NavigatorState>(debugLabel: 'admin');

    return GoRouter(
      navigatorKey: rootNavigatorKey,
      initialLocation: initialLocation ?? splash,
      refreshListenable: GoRouterRefreshStream(sessionCubit.stream),
      redirect: (context, state) {
        final sessionState = sessionCubit.state;
        final currentLoc = state.matchedLocation;

        final isInitial = sessionState.status == AppSessionStatus.initial;
        final isUnactivated =
            sessionState.status == AppSessionStatus.unactivated;
        final isAuthenticating =
            sessionState.status == AppSessionStatus.authenticating;
        final isUnauthenticated =
            sessionState.status == AppSessionStatus.unauthenticated;
        final isAuthenticated = sessionState.isAuthenticated;

        final isSplash = currentLoc == splash;
        final isActivation = currentLoc == activation;
        final isLogin = currentLoc == login;

        if (!isSplash && !isActivation && !isLogin) {
          _lastKnownLocation = state.uri.toString();
        }

        if (isInitial) {
          return isSplash ? null : splash;
        }

        if (isUnactivated) {
          return isActivation ? null : activation;
        }

        if (isAuthenticating) {
          return (isActivation || isLogin) ? null : login;
        }

        if (isUnauthenticated) {
          return isLogin ? null : login;
        }

        if (isAuthenticated && (isSplash || isActivation || isLogin)) {
          return _lastKnownLocation ?? dashboard;
        }

        return null;
      },
      routes: [
        GoRoute(
          path: splash,
          builder: (context, state) => const SplashScreen(),
        ),
        GoRoute(
          path: activation,
          builder: (context, state) => const ActivationScreen(),
        ),
        GoRoute(
          path: login,
          builder: (context, state) => const LoginScreen(),
        ),
        StatefulShellRoute.indexedStack(
          builder: (context, state, navigationShell) {
            return HomeMenusScreen(navigationShell: navigationShell);
          },
          branches: [
            StatefulShellBranch(
              navigatorKey: dashboardKey,
              routes: [
                GoRoute(
                  path: dashboard,
                  builder: (context, state) => const DashboardScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: appointmentsKey,
              routes: [
                GoRoute(
                  path: appointments,
                  builder: (context, state) => const AppointmentsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: requestsKey,
              routes: [
                GoRoute(
                  path: appointmentRequests,
                  builder: (context, state) =>
                      const AppointmentRequestsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: clientsKey,
              routes: [
                GoRoute(
                  path: clients,
                  builder: (context, state) => const ClientsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: productsKey,
              routes: [
                GoRoute(
                  path: products,
                  builder: (context, state) => const ProductsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: invoicesKey,
              routes: [
                GoRoute(
                  path: invoices,
                  builder: (context, state) => const InvoicesScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: receiptsKey,
              routes: [
                GoRoute(
                  path: receipts,
                  builder: (context, state) => const ReceiptsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: devolutionsKey,
              routes: [
                GoRoute(
                  path: devolutions,
                  builder: (context, state) => const DevolutionsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: cashMovementsKey,
              routes: [
                GoRoute(
                  path: cashMovements,
                  builder: (context, state) => const CashMovementsScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              navigatorKey: adminKey,
              routes: [
                GoRoute(
                  path: administration,
                  builder: (context, state) => const AdministrationScreen(),
                  routes: [
                    GoRoute(
                      path: 'branches',
                      builder: (context, state) => const BranchesScreen(),
                    ),
                    GoRoute(
                      path: 'users',
                      builder: (context, state) => const UsersScreen(),
                    ),
                    GoRoute(
                      path: 'bank-accounts',
                      builder: (context, state) => const BankAccountsScreen(),
                    ),
                    GoRoute(
                      path: 'settings',
                      builder: (context, state) => const AppSettingsScreen(),
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
      ],
    );
  }
}
