import 'package:appointment_business/appointment_business.dart';

import '../cubits/app_session/app_session_cubit.dart';
import '../src/core/app_config_manager.dart';
import 'config/get_it_config.dart';

/// Composition root de la aplicación (patrón OKF `di_flutter.md`).
///
/// Instancia DataSources, Repositories (provistos vía [MultiRepositoryProvider])
/// y los cubits globales registrados en [getIt].
class AppDependencies {
  AppDependencies._({
    required this.appSessionCubit,
    required this.appSettingsCubit,
    required this.authRepository,
    required this.appSettingsRepository,
    required this.appointmentsRepository,
    required this.appointmentRequestsRepository,
    required this.bankAccountsRepository,
    required this.branchesRepository,
    required this.cashMovementsRepository,
    required this.clientsRepository,
    required this.devolutionsRepository,
    required this.invoiceCancellationRequestsRepository,
    required this.invoicesRepository,
    required this.productMovementsRepository,
    required this.productsRepository,
    required this.receiptCancellationRequestsRepository,
    required this.receiptsRepository,
    required this.servinRepository,
    required this.usersRepository,
  });

  factory AppDependencies.create() {
    final configManager = AppConfigManager.instance;
    if (!getIt.isRegistered<AppConfigManager>()) {
      getIt.registerSingleton<AppConfigManager>(configManager);
    }

    // DataSources (singletons del paquete)
    final authRepository = AuthRepository(AuthDataSource());
    final appSettingsRepository = AppSettingsRepository(AppSettingsDataSource());
    final appointmentsRepository = AppointmentsRepository(
      AppointmentsDataSource(),
    );
    final appointmentRequestsRepository = AppointmentRequestsRepository(
      AppointmentRequestsDataSource(),
    );
    final bankAccountsRepository = BankAccountsRepository(
      BankAccountsDataSource(),
    );
    final branchesRepository = BranchesRepository(BranchesDataSource());
    final cashMovementsRepository = CashMovementsRepository(
      CashMovementsDataSource(),
    );
    final clientsRepository = ClientsRepository(ClientsDataSource());
    final devolutionsRepository = DevolutionsRepository(
      DevolutionsDataSource(),
    );
    final invoiceCancellationRequestsRepository =
        InvoiceCancellationRequestsRepository(
          InvoiceCancellationRequestsDataSource(),
        );
    final invoicesRepository = InvoicesRepository(InvoicesDataSource());
    final productMovementsRepository = ProductMovementsRepository(
      ProductMovementsDataSource(),
    );
    final productsRepository = ProductsRepository(ProductsDataSource());
    final receiptCancellationRequestsRepository =
        ReceiptCancellationRequestsRepository(
          ReceiptCancellationRequestsDataSource(),
        );
    final receiptsRepository = ReceiptsRepository(ReceiptsDataSource());
    final servinRepository = ServinRepository(ServinDataSource());
    final usersRepository = UsersRepository(UsersDataSource());

    // Cubits globales (GetIt)
    final appSessionCubit = AppSessionCubit(
      authRepository: authRepository,
      branchesRepository: branchesRepository,
      configManager: configManager,
      servinRepository: servinRepository,
    );
    final appSettingsCubit = AppSettingsCubit(appSettingsRepository);

    if (!getIt.isRegistered<AppSessionCubit>()) {
      getIt.registerSingleton<AppSessionCubit>(appSessionCubit);
    }
    if (!getIt.isRegistered<AppSettingsCubit>()) {
      getIt.registerSingleton<AppSettingsCubit>(appSettingsCubit);
    }

    return AppDependencies._(
      appSessionCubit: appSessionCubit,
      appSettingsCubit: appSettingsCubit,
      authRepository: authRepository,
      appSettingsRepository: appSettingsRepository,
      appointmentsRepository: appointmentsRepository,
      appointmentRequestsRepository: appointmentRequestsRepository,
      bankAccountsRepository: bankAccountsRepository,
      branchesRepository: branchesRepository,
      cashMovementsRepository: cashMovementsRepository,
      clientsRepository: clientsRepository,
      devolutionsRepository: devolutionsRepository,
      invoiceCancellationRequestsRepository:
          invoiceCancellationRequestsRepository,
      invoicesRepository: invoicesRepository,
      productMovementsRepository: productMovementsRepository,
      productsRepository: productsRepository,
      receiptCancellationRequestsRepository:
          receiptCancellationRequestsRepository,
      receiptsRepository: receiptsRepository,
      servinRepository: servinRepository,
      usersRepository: usersRepository,
    );
  }

  final AppSessionCubit appSessionCubit;
  final AppSettingsCubit appSettingsCubit;
  final AuthRepository authRepository;
  final AppSettingsRepository appSettingsRepository;
  final AppointmentsRepository appointmentsRepository;
  final AppointmentRequestsRepository appointmentRequestsRepository;
  final BankAccountsRepository bankAccountsRepository;
  final BranchesRepository branchesRepository;
  final CashMovementsRepository cashMovementsRepository;
  final ClientsRepository clientsRepository;
  final DevolutionsRepository devolutionsRepository;
  final InvoiceCancellationRequestsRepository
  invoiceCancellationRequestsRepository;
  final InvoicesRepository invoicesRepository;
  final ProductMovementsRepository productMovementsRepository;
  final ProductsRepository productsRepository;
  final ReceiptCancellationRequestsRepository
  receiptCancellationRequestsRepository;
  final ReceiptsRepository receiptsRepository;
  final ServinRepository servinRepository;
  final UsersRepository usersRepository;
}
