import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  test('PublicServinModel normalizes trailing slash and parses fields', () {
    final model = PublicServinModel.fromJson({
      'name': 'Clínica Cometa',
      'nickname': 'clinica-cometa',
      'url': 'https://api.cometabox.com///',
      'isActive': true,
      'isMultiBranch': true,
      'isUsingExpirationDate': false,
      'isDemo': false,
    });

    expect(model.name, 'Clínica Cometa');
    expect(model.nickname, 'clinica-cometa');
    expect(model.url, 'https://api.cometabox.com');
    expect(model.isActive, isTrue);
    expect(model.isMultiBranch, isTrue);
    expect(model.isUsingExpirationDate, isFalse);
    expect(model.isDemo, isFalse);
    expect(model.toJson()['url'], 'https://api.cometabox.com');
  });

  test('ServinDataSource throws StateError when ORIGIN_SERVER_URL is empty', () async {
    final ds = ServinDataSource();
    await expectLater(
      ds.getActiveServin(apiKey: '123456', nickname: 'acme'),
      throwsA(isA<StateError>()),
    );
  });

  test('ServinRepository delegates getActiveServin and maps model', () async {
    final repo = ServinRepository(_StubServinDataSource());
    final servin = await repo.getActiveServin(
      apiKey: '123456',
      nickname: 'acme',
      originServerUrl: 'https://sm.example.com',
    );

    expect(servin.nickname, 'acme');
    expect(servin.url, 'https://cometa.example.com');
  });
}

class _StubServinDataSource implements ServinDataSource {
  @override
  Future<Map<String, dynamic>> getActiveServin({
    required String apiKey,
    required String nickname,
    String? originServerUrl,
  }) async {
    return {
      'name': 'Acme Clinic',
      'nickname': nickname,
      'url': 'https://cometa.example.com/',
      'isActive': true,
      'isMultiBranch': false,
      'isUsingExpirationDate': true,
      'isDemo': false,
    };
  }

  @override
  Future<Map<String, dynamic>> getCurrentDemoServin({
    String? originServerUrl,
  }) async {
    return {};
  }

  @override
  Future<Map<String, dynamic>> getServinStatus() async {
    return {};
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}
