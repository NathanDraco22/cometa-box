import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

class _TestConfig implements AppointmentClientConfig {
  const _TestConfig(
    this.baseUrl, {
    this.apiKey,
    this.tenant = '',
    this.branchId = 'ORIGIN_BRANCH',
  });

  @override
  final String baseUrl;

  @override
  final String? apiKey;

  @override
  final String tenant;

  @override
  final String branchId;
}

void main() {
  setUp(() {
    TokenManager.instance.clear();
  });

  tearDown(() {
    TokenManager.instance.clear();
  });

  test('generateUri usa baseUrl y query params', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com/'),
    );

    final uri = HttpTools.generateUri(
      '/appointments',
      queryParameters: {
        'search': 'ana',
        'startFrom': '-20131200000',
        'limit': '10',
      },
    );

    expect(uri.scheme, 'https');
    expect(uri.host, 'api.example.com');
    expect(uri.path, '/api/v1/appointments');
    expect(uri.queryParameters['search'], 'ana');
    expect(uri.queryParameters['startFrom'], '-20131200000');
    expect(uri.queryParameters['limit'], '10');
  });

  test('generateUri sin query params conserva la ruta limpia', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com'),
    );

    final uri = HttpTools.generateUri('/users/user-1');

    expect(uri.toString(), 'https://api.example.com/api/v1/users/user-1');
  });

  test('headers JWT con Bearer y Content-Type', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com', tenant: 'mi-servin'),
    );
    TokenManager.instance.setTokens(
      accessToken: 'jwt-token',
      refreshToken: 'refresh-token',
    );

    final headers = HttpTools.generateAuthHeaders();

    expect(headers['Content-Type'], 'application/json');
    expect(headers['Authorization'], 'Bearer jwt-token');
    expect(headers['X-Servin'], 'mi-servin');
    expect(headers.containsKey('X-API-KEY'), isFalse);
  });

  test('headers con API Key usan X-API-KEY', () {
    AppointmentClient.instance.configure(
      const _TestConfig(
        'https://api.example.com',
        apiKey: 'api-key-123',
        tenant: 'mi-servin',
      ),
    );
    TokenManager.instance.setTokens(
      accessToken: 'jwt-token',
      refreshToken: 'refresh-token',
    );

    final headers = HttpTools.generateAuthHeaders(useApiKey: true);

    expect(headers['Content-Type'], 'application/json');
    expect(headers['X-API-KEY'], 'api-key-123');
    expect(headers['X-Servin'], 'mi-servin');
    expect(headers.containsKey('Authorization'), isFalse);
  });

  test('useApiKey sin llave cae al Bearer del JWT', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com'),
    );
    TokenManager.instance.setTokens(
      accessToken: 'jwt-token',
      refreshToken: 'refresh-token',
    );

    final headers = HttpTools.generateAuthHeaders(useApiKey: true);

    expect(headers['Content-Type'], 'application/json');
    expect(headers['Authorization'], 'Bearer jwt-token');
    expect(headers.containsKey('X-API-KEY'), isFalse);
  });

  test('sin sesión ni llave solo envía Content-Type y X-Branch', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com'),
    );

    final headers = HttpTools.generateAuthHeaders(useApiKey: true);

    expect(headers, {
      'Content-Type': 'application/json',
      'X-Branch': 'ORIGIN_BRANCH',
    });
  });

  test('tenant vacío no envía X-Servin y mantiene X-Branch', () {
    AppointmentClient.instance.configure(
      const _TestConfig('https://api.example.com', tenant: ''),
    );

    final headers = HttpTools.generateAuthHeaders();

    expect(headers.containsKey('X-Servin'), isFalse);
    expect(headers['X-Branch'], 'ORIGIN_BRANCH');
    expect(AppointmentClient.instance.tenant, isEmpty);
  });

  test('withActiveBranch fuerza la sucursal activa en bodies de creación', () {
    AppointmentClient.instance.configure(
      const _TestConfig(
        'https://api.example.com',
        tenant: 'mi-servin',
        branchId: 'BR-0001',
      ),
    );

    final invoiceBody = const CreateInvoice(clientId: 'client-1').toJson();
    expect(invoiceBody['branchId'], 'ORIGIN_BRANCH');

    final normalized = HttpTools.withActiveBranch(invoiceBody);

    expect(normalized['branchId'], 'BR-0001');
    // El body original no se muta.
    expect(invoiceBody['branchId'], 'ORIGIN_BRANCH');

    final movement = HttpTools.withActiveBranch(
      const CreateCashMovement(
        type: CashMovementType.cashIn,
        amount: 100,
        reason: 'Fondo',
      ).toJson(),
    );
    expect(movement['branchId'], 'BR-0001');
  });

  test('withActiveBranch conserva el body cuando no hay sucursal', () {
    final body = <String, dynamic>{'name': 'Sin sucursal'};

    final normalized = HttpTools.withActiveBranch(body, branchId: '');

    expect(normalized, same(body));
    expect(normalized.containsKey('branchId'), isFalse);
  });

  test('setBranchId y branchId en config actualizan X-Branch', () {
    AppointmentClient.instance.configure(
      const _TestConfig(
        'https://api.example.com',
        tenant: 'mi-servin',
        branchId: 'BR-0001',
      ),
    );

    expect(AppointmentClient.instance.branchId, 'BR-0001');
    expect(HttpTools.generateAuthHeaders()['X-Branch'], 'BR-0001');

    AppointmentClient.instance.setBranchId('BR-0002');
    expect(AppointmentClient.instance.branchId, 'BR-0002');
    expect(HttpTools.generateAuthHeaders()['X-Branch'], 'BR-0002');
  });
}
