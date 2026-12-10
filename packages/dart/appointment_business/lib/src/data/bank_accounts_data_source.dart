import '../domain/query_params/bank_account_query_params.dart';
import '../services/http_service.dart';
import '../tools/http_tool.dart';

class BankAccountsDataSource with HttpService {
  BankAccountsDataSource._();
  static final BankAccountsDataSource instance = BankAccountsDataSource._();
  factory BankAccountsDataSource() {
    return instance;
  }

  static const _endpoint = '/bank-accounts';

  Future<Map<String, dynamic>> createBankAccount(
    Map<String, dynamic> bankAccount,
  ) async {
    final uri = HttpTools.generateUri(_endpoint);
    final headers = HttpTools.generateAuthHeaders();
    return postQuery(uri, bankAccount, headers: headers);
  }

  Future<Map<String, dynamic>> getAllBankAccounts({
    BankAccountQueryParams? params,
  }) async {
    final uri = HttpTools.generateUri(
      _endpoint,
      queryParameters: params?.toMap(),
    );
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>?> getBankAccountById(
    String bankAccountId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$bankAccountId');
    final headers = HttpTools.generateAuthHeaders();
    return getQuery(uri, headers: headers);
  }

  Future<Map<String, dynamic>> updateBankAccountById(
    String bankAccountId,
    Map<String, dynamic> body,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$bankAccountId');
    final headers = HttpTools.generateAuthHeaders();
    return patchQuery(uri, body: body, headers: headers);
  }

  Future<Map<String, dynamic>> deleteBankAccountById(
    String bankAccountId,
  ) async {
    final uri = HttpTools.generateUri('$_endpoint/$bankAccountId');
    final headers = HttpTools.generateAuthHeaders();
    return deleteQuery(uri, headers: headers);
  }
}
