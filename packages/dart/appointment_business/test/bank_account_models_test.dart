import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('BaseBankAccount', () {
    test('toJson incluye todos los campos del contrato', () {
      const account = BaseBankAccount(
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        countryCode: 'HN',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
        accountNumber: '741234567',
      );

      expect(account.toJson(), {
        'bankCode': 'HN_BAC',
        'bankName': 'BAC Credomatic Honduras',
        'countryCode': 'HN',
        'accountName': 'BAC Ventas POS',
        'holderName': 'Inversiones Neptuno S.A.',
        'accountNumber': '741234567',
        'isActive': true,
      });
    });
  });

  group('CreateBankAccount', () {
    test('toJson envía los datos y defaults opcionales', () {
      const account = CreateBankAccount(
        bankCode: 'OTHER',
        bankName: 'Cooperativa Sagrada Familia',
        accountName: 'Caja Chica',
        holderName: 'Comercial Uno',
      );

      expect(account.toJson(), {
        'bankCode': 'OTHER',
        'bankName': 'Cooperativa Sagrada Familia',
        'countryCode': '',
        'accountName': 'Caja Chica',
        'holderName': 'Comercial Uno',
        'accountNumber': '',
        'isActive': true,
      });
    });
  });

  group('UpdateBankAccount', () {
    test('toJson omite los campos nulos', () {
      expect(const UpdateBankAccount().toJson(), isEmpty);

      expect(
        const UpdateBankAccount(
          bankName: 'Banco Nuevo',
          accountName: 'Caja 2',
          isActive: false,
        ).toJson(),
        {
          'bankName': 'Banco Nuevo',
          'accountName': 'Caja 2',
          'isActive': false,
        },
      );
    });
  });

  group('BankAccountInDb', () {
    test('fromJson/toJson conserva todos los campos', () {
      final account = BankAccountInDb.fromJson({
        'id': 'ba-1',
        'bankCode': 'HN_BAC',
        'bankName': 'BAC Credomatic Honduras',
        'countryCode': 'HN',
        'accountName': 'BAC Ventas POS',
        'holderName': 'Inversiones Neptuno S.A.',
        'accountNumber': '741234567',
        'isActive': true,
        'searchPrefixes': ['bac', 'ventas'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': false,
        'deletedAt': null,
      });

      expect(account.id, 'ba-1');
      expect(account.bankCode, 'HN_BAC');
      expect(account.bankName, 'BAC Credomatic Honduras');
      expect(account.countryCode, 'HN');
      expect(account.accountName, 'BAC Ventas POS');
      expect(account.holderName, 'Inversiones Neptuno S.A.');
      expect(account.accountNumber, '741234567');
      expect(account.isActive, isTrue);
      expect(account.searchPrefixes, ['bac', 'ventas']);
      expect(account.createdAt, 1000);
      expect(account.updatedAt, 2000);
      expect(account.isDeleted, isFalse);
      expect(account.deletedAt, isNull);

      final json = account.toJson();
      expect(json['id'], 'ba-1');
      expect(json['bankCode'], 'HN_BAC');
      expect(json['isActive'], isTrue);
      expect(json['searchPrefixes'], ['bac', 'ventas']);
      expect(json.containsKey('deletedAt'), isTrue);
    });

    test('fromJson aplica defaults tolerantes', () {
      final account = BankAccountInDb.fromJson({'id': 'ba-2'});

      expect(account.bankCode, '');
      expect(account.bankName, '');
      expect(account.countryCode, '');
      expect(account.accountName, '');
      expect(account.holderName, '');
      expect(account.accountNumber, '');
      expect(account.isActive, isTrue);
      expect(account.searchPrefixes, isEmpty);
      expect(account.createdAt, 0);
      expect(account.updatedAt, isNull);
      expect(account.isDeleted, isFalse);
      expect(account.deletedAt, isNull);
    });

    test('copyWith reemplaza solo los campos indicados', () {
      const original = BankAccountInDb(
        id: 'ba-1',
        bankCode: 'HN_BAC',
        bankName: 'BAC Credomatic Honduras',
        accountName: 'BAC Ventas POS',
        holderName: 'Inversiones Neptuno S.A.',
      );

      final updated = original.copyWith(
        accountName: 'BAC Caja 2',
        isActive: false,
      );

      expect(updated.id, 'ba-1');
      expect(updated.bankName, 'BAC Credomatic Honduras');
      expect(updated.accountName, 'BAC Caja 2');
      expect(updated.isActive, isFalse);
    });
  });

  group('BankAccountSnapshot', () {
    test('fromJson/toJson hace roundtrip', () {
      const json = {
        'id': 'ba-1',
        'bankCode': 'HN_BAC',
        'bankName': 'BAC Credomatic Honduras',
        'accountName': 'BAC Ventas POS',
        'holderName': 'Inversiones Neptuno S.A.',
        'accountNumber': '741234567',
      };

      final snapshot = BankAccountSnapshot.fromJson(json);

      expect(snapshot.id, 'ba-1');
      expect(snapshot.bankCode, 'HN_BAC');
      expect(snapshot.bankName, 'BAC Credomatic Honduras');
      expect(snapshot.accountName, 'BAC Ventas POS');
      expect(snapshot.holderName, 'Inversiones Neptuno S.A.');
      expect(snapshot.accountNumber, '741234567');
      expect(snapshot.toJson(), json);
    });
  });

  group('BankAccountQueryParams', () {
    test('toMap stringifica booleanos y enteros, omite nulls', () {
      const params = BankAccountQueryParams(
        onlyActive: true,
        limit: 10,
        offset: 20,
      );

      expect(params.toMap(), {
        'onlyActive': 'true',
        'limit': '10',
        'offset': '20',
      });
    });

    test('toMap vacío sin filtros', () {
      expect(const BankAccountQueryParams().toMap(), isEmpty);
    });
  });

  group('Catálogo de bancos', () {
    test('contiene los seis países y OTHER', () {
      final countryCodes = centralAmericaBanks
          .map((bank) => bank.countryCode)
          .toSet();

      expect(
        countryCodes,
        containsAll(['GT', 'SV', 'HN', 'NI', 'CR', 'PA', 'OTHER']),
      );
    });

    test('getBankByCode normaliza mayúsculas y espacios', () {
      final bac = getBankByCode(' hn_bac ');

      expect(bac, isNotNull);
      expect(bac!.name, 'BAC Credomatic Honduras');
      expect(bac.shortName, 'BAC Credomatic');
      expect(getBankByCode('XX_UNKNOWN'), isNull);
    });

    test('getBanksByCountry filtra por país', () {
      final honduras = getBanksByCountry('hn');

      expect(honduras, isNotEmpty);
      expect(honduras.every((bank) => bank.countryCode == 'HN'), isTrue);
      expect(getBanksByCountry('XX'), isEmpty);
    });

    test('OTHER es la opción genérica', () {
      final other = getBankByCode('OTHER');

      expect(other, isNotNull);
      expect(other!.countryCode, 'OTHER');
      expect(other.name, 'Otro Banco / Cooperativa');
    });
  });
}
