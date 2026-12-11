import 'package:appointment_business/appointment_business.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'app_dependencies.dart';

/// Provee los repositorios de dominio al árbol de widgets (patrón OKF).
class ProviderContainer extends StatelessWidget {
  const ProviderContainer({
    super.key,
    required this.dependencies,
    required this.child,
  });

  final AppDependencies dependencies;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return MultiRepositoryProvider(
      providers: [
        RepositoryProvider<AuthRepository>.value(
          value: dependencies.authRepository,
        ),
        RepositoryProvider<AppSettingsRepository>.value(
          value: dependencies.appSettingsRepository,
        ),
        RepositoryProvider<AppointmentsRepository>.value(
          value: dependencies.appointmentsRepository,
        ),
        RepositoryProvider<AppointmentRequestsRepository>.value(
          value: dependencies.appointmentRequestsRepository,
        ),
        RepositoryProvider<BankAccountsRepository>.value(
          value: dependencies.bankAccountsRepository,
        ),
        RepositoryProvider<BranchesRepository>.value(
          value: dependencies.branchesRepository,
        ),
        RepositoryProvider<CashMovementsRepository>.value(
          value: dependencies.cashMovementsRepository,
        ),
        RepositoryProvider<ClientsRepository>.value(
          value: dependencies.clientsRepository,
        ),
        RepositoryProvider<DevolutionsRepository>.value(
          value: dependencies.devolutionsRepository,
        ),
        RepositoryProvider<InvoiceCancellationRequestsRepository>.value(
          value: dependencies.invoiceCancellationRequestsRepository,
        ),
        RepositoryProvider<InvoicesRepository>.value(
          value: dependencies.invoicesRepository,
        ),
        RepositoryProvider<ProductMovementsRepository>.value(
          value: dependencies.productMovementsRepository,
        ),
        RepositoryProvider<ProductsRepository>.value(
          value: dependencies.productsRepository,
        ),
        RepositoryProvider<ReceiptCancellationRequestsRepository>.value(
          value: dependencies.receiptCancellationRequestsRepository,
        ),
        RepositoryProvider<ReceiptsRepository>.value(
          value: dependencies.receiptsRepository,
        ),
        RepositoryProvider<ServinRepository>.value(
          value: dependencies.servinRepository,
        ),
        RepositoryProvider<UsersRepository>.value(
          value: dependencies.usersRepository,
        ),
      ],
      child: child,
    );
  }
}
