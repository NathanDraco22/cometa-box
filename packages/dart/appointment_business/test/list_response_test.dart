import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  test('ListResponse.fromJson parsea count y data', () {
    final response = ListResponse<ClientInDb>.fromJson({
      'count': 2,
      'data': [
        {'id': 'c1', 'fullName': 'Ana', 'phone': '111', 'createdAt': 1000},
        {'id': 'c2', 'fullName': 'Luis', 'phone': '222', 'createdAt': 2000},
      ],
    }, ClientInDb.fromJson);

    expect(response.count, 2);
    expect(response.data, hasLength(2));
    expect(response.data.first.fullName, 'Ana');
    expect(response.data.last.id, 'c2');
  });

  test('ListResponse.fromJson tolera data ausente', () {
    final response = ListResponse<UserInDb>.fromJson({
      'count': 0,
    }, UserInDb.fromJson);

    expect(response.count, 0);
    expect(response.data, isEmpty);
  });
}
