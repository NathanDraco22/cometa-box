import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('User', () {
    final userJson = <String, dynamic>{
      'id': 'user-1',
      'username': 'ana',
      'fullName': 'Ana Pérez',
      'email': 'ana@example.com',
      'phone': '+525555555555',
      'role': 'admin',
      'accessLevel': 100,
      'canReceiveAppointments': true,
      'telegramChatId': '12345',
      'isActive': true,
      'searchPrefixes': ['a', 'an', 'ana'],
      'createdAt': 1700000000000,
      'updatedAt': 1700000001000,
      'isDeleted': false,
    };

    test(
      'UserInDb.fromJson parsea el contrato y toJson no expone password',
      () {
        final user = UserInDb.fromJson(userJson);

        expect(user.id, 'user-1');
        expect(user.username, 'ana');
        expect(user.fullName, 'Ana Pérez');
        expect(user.role, UserRole.admin);
        expect(user.accessLevel, 100);
        expect(user.canReceiveAppointments, isTrue);
        expect(user.searchPrefixes, ['a', 'an', 'ana']);
        expect(user.createdAt, 1700000000000);
        expect(user.updatedAt, 1700000001000);
        expect(user.isDeleted, isFalse);

        final json = user.toJson();
        expect(json['id'], 'user-1');
        expect(json['createdAt'], 1700000000000);
        expect(json.containsKey('password'), isFalse);
      },
    );

    test('CreateUser.toJson incluye password y defaults', () {
      const create = CreateUser(
        username: 'luis',
        fullName: 'Luis Soto',
        password: 'secret',
      );

      expect(create.toJson(), {
        'username': 'luis',
        'fullName': 'Luis Soto',
        'email': null,
        'phone': null,
        'role': 'staff',
        'accessLevel': 10,
        'canReceiveAppointments': false,
        'telegramChatId': null,
        'isActive': true,
        'defaultBranchId': 'ORIGIN_BRANCH',
        'password': 'secret',
      });
    });

    test('UpdateUser.toJson omite nulls', () {
      const update = UpdateUser(fullName: 'Luis Actualizado', accessLevel: 50);

      expect(update.toJson(), {
        'fullName': 'Luis Actualizado',
        'accessLevel': 50,
      });
    });
  });

  group('Client', () {
    final clientJson = <String, dynamic>{
      'id': 'client-1',
      'fullName': 'María López',
      'phone': '+521111111111',
      'email': 'maria@example.com',
      'notes': 'Cliente frecuente',
      'searchPrefixes': ['m', 'ma', 'mar'],
      'createdAt': 1700000000000,
      'updatedAt': null,
      'isDeleted': false,
    };

    test('ClientInDb.fromJson/toJson', () {
      final client = ClientInDb.fromJson(clientJson);

      expect(client.id, 'client-1');
      expect(client.fullName, 'María López');
      expect(client.phone, '+521111111111');
      expect(client.email, 'maria@example.com');
      expect(client.notes, 'Cliente frecuente');
      expect(client.searchPrefixes, ['m', 'ma', 'mar']);
      expect(client.createdAt, 1700000000000);
      expect(client.updatedAt, isNull);

      final json = client.toJson();
      expect(json['id'], 'client-1');
      expect(json['fullName'], 'María López');
      expect(json['createdAt'], 1700000000000);
    });

    test('CreateClient.toJson y UpdateClient.toJson', () {
      const create = CreateClient(fullName: 'Pedro', phone: '555');
      expect(create.toJson(), {
        'fullName': 'Pedro',
        'phone': '555',
        'email': null,
        'notes': null,
      });

      const update = UpdateClient(notes: 'VIP');
      expect(update.toJson(), {'notes': 'VIP'});
    });
  });

  group('Appointment', () {
    final appointmentJson = <String, dynamic>{
      'id': 'appt-1',
      'title': 'Consulta',
      'reason': 'Revisión',
      'serviceType': 'general',
      'modality': 'remote',
      'location': 'Zoom',
      'priority': 'urgent',
      'clientId': 'client-1',
      'clientName': 'María López',
      'clientPhone': '+521111111111',
      'assignedUserId': 'user-1',
      'assignedUserName': 'Ana Pérez',
      'createdByUserId': 'user-2',
      'startAt': 1700000000000,
      'endAt': 1700003600000,
      'status': 'confirmed',
      'confirmedAt': 1699999999000,
      'cancelledReason': null,
      'notes': 'Llevar estudios',
      'internalNotes': 'Sala 2',
      'sourceRequestId': 'req-1',
      'rrule': 'FREQ=WEEKLY;COUNT=4',
      'recurrenceSeriesId': 'series-1',
      'recurrenceExceptionDates': [1700604800000],
      'isRecurrenceException': true,
      'originalStartAt': 1700000000000,
      'searchPrefixes': ['c', 'co', 'con'],
      'createdAt': 1699000000000,
      'updatedAt': 1699000001000,
      'isDeleted': false,
    };

    test('AppointmentInDb.fromJson/toJson conserva todos los campos', () {
      final appointment = AppointmentInDb.fromJson(appointmentJson);

      expect(appointment.id, 'appt-1');
      expect(appointment.title, 'Consulta');
      expect(appointment.modality, AppointmentModality.remote);
      expect(appointment.priority, AppointmentPriority.urgent);
      expect(appointment.status, AppointmentStatus.confirmed);
      expect(appointment.startAt, 1700000000000);
      expect(appointment.endAt, 1700003600000);
      expect(appointment.rrule, 'FREQ=WEEKLY;COUNT=4');
      expect(appointment.recurrenceSeriesId, 'series-1');
      expect(appointment.recurrenceExceptionDates, [1700604800000]);
      expect(appointment.isRecurrenceException, isTrue);
      expect(appointment.originalStartAt, 1700000000000);

      final json = appointment.toJson();
      expect(json['id'], 'appt-1');
      expect(json['recurrenceExceptionDates'], [1700604800000]);
      expect(json['isDeleted'], isFalse);
    });

    test('CreateAppointment.toJson incluye campos requeridos y defaults', () {
      const create = CreateAppointment(
        reason: 'Consulta',
        clientId: 'client-1',
        clientName: 'María',
        clientPhone: '555',
        assignedUserId: 'user-1',
        assignedUserName: 'Ana',
        createdByUserId: 'user-2',
        startAt: 1000,
        endAt: 2000,
      );

      final json = create.toJson();
      expect(json['reason'], 'Consulta');
      expect(json['modality'], 'in_person');
      expect(json['priority'], 'normal');
      expect(json['status'], 'scheduled');
      expect(json['recurrenceExceptionDates'], isEmpty);
      expect(json['isRecurrenceException'], isFalse);
    });

    test('UpdateAppointment.toJson omite nulls', () {
      const update = UpdateAppointment(status: 'cancelled');
      expect(update.toJson(), {'status': 'cancelled'});
    });
  });

  group('AppointmentRequest', () {
    final requestJson = <String, dynamic>{
      'id': 'req-1',
      'requesterName': 'Carlos Ruiz',
      'phone': '5551234',
      'reason': 'Dolor de espalda',
      'preferredStartAt': 1700000000000,
      'preferredUserId': 'user-1',
      'status': 'pending',
      'resolvedAppointmentId': null,
      'resolvedClientId': null,
      'resolvedByUserId': null,
      'resolvedAt': null,
      'rejectionReason': null,
      'searchPrefixes': ['c', 'ca', 'car'],
      'createdAt': 1699000000000,
      'updatedAt': null,
      'isDeleted': false,
    };

    test('AppointmentRequestInDb.fromJson/toJson', () {
      final request = AppointmentRequestInDb.fromJson(requestJson);

      expect(request.id, 'req-1');
      expect(request.requesterName, 'Carlos Ruiz');
      expect(request.phone, '5551234');
      expect(request.reason, 'Dolor de espalda');
      expect(request.preferredStartAt, 1700000000000);
      expect(request.status, AppointmentRequestStatus.pending);
      expect(request.searchPrefixes, ['c', 'ca', 'car']);
      expect(request.createdAt, 1699000000000);

      final json = request.toJson();
      expect(json['id'], 'req-1');
      expect(json['requesterName'], 'Carlos Ruiz');
    });

    test('CreateAppointmentRequest.toJson incluye defaults', () {
      const create = CreateAppointmentRequest(
        requesterName: 'Carlos',
        phone: '555',
        reason: 'Consulta',
      );

      final json = create.toJson();
      expect(json['status'], 'pending');
      expect(json['requesterName'], 'Carlos');
    });

    test('UpdateAppointmentRequest.toJson omite nulls', () {
      const update = UpdateAppointmentRequest(status: 'cancelled');
      expect(update.toJson(), {'status': 'cancelled'});
    });

    test(
      'ApproveAppointmentRequest.toJson y RejectAppointmentRequest.toJson',
      () {
        const approve = ApproveAppointmentRequest(
          assignedUserId: 'user-1',
          startAt: 1000,
          endAt: 2000,
          clientId: 'client-1',
          notes: 'Nota',
        );

        expect(approve.toJson(), {
          'assignedUserId': 'user-1',
          'startAt': 1000,
          'endAt': 2000,
          'clientId': 'client-1',
          'notes': 'Nota',
        });

        const reject = RejectAppointmentRequest(rejectionReason: 'Sin cupo');
        expect(reject.toJson(), {'rejectionReason': 'Sin cupo'});
      },
    );

    test(
      'ApproveAppointmentRequestResult.fromJson anida las tres entidades',
      () {

        final result = ApproveAppointmentRequestResult.fromJson({
          'appointment': {
            'id': 'appt-1',
            'reason': 'Consulta',
            'clientId': 'client-1',
            'clientName': 'María',
            'clientPhone': '555',
            'assignedUserId': 'user-1',
            'assignedUserName': 'Ana',
            'createdByUserId': 'user-2',
            'startAt': 1000,
            'endAt': 2000,
            'createdAt': 900,
          },
          'client': {
            'id': 'client-1',
            'fullName': 'María',
            'phone': '555',
            'createdAt': 900,
          },
          'request': {
            'id': 'req-1',
            'requesterName': 'Carlos',
            'phone': '555',
            'reason': 'Consulta',
            'status': 'approved',
            'createdAt': 900,
          },
        });

        expect(result.appointment.id, 'appt-1');
        expect(result.client.id, 'client-1');
        expect(result.request.status, AppointmentRequestStatus.approved);
      },
    );
  });

  group('Cuentas bancarias en documentos', () {
    const snapshotJson = <String, dynamic>{
      'id': 'ba-1',
      'bankCode': 'HN_BAC',
      'bankName': 'BAC Credomatic Honduras',
      'accountName': 'BAC Ventas POS',
      'holderName': 'Inversiones Neptuno S.A.',
      'accountNumber': '741234567',
    };

    test('InvoiceInDb conserva bankAccountId y bankAccountSnapshot', () {
      final invoice = InvoiceInDb.fromJson({
        'id': 'inv-1',
        'docNumber': 'FAC-000001',
        'clientId': 'c1',
        'paymentType': 'transfer',
        'bankReference': 'REF-1',
        'bankAccountId': 'ba-1',
        'bankAccountSnapshot': snapshotJson,
        'createdAt': 1,
      });

      expect(invoice.bankAccountId, 'ba-1');
      expect(invoice.bankAccountSnapshot!.holderName, 'Inversiones Neptuno S.A.');

      final json = invoice.toJson();
      expect(json['bankAccountId'], 'ba-1');
      expect(json['bankAccountSnapshot'], snapshotJson);
    });

    test('ReceiptInDb conserva bankAccountId y bankAccountSnapshot', () {
      final receipt = ReceiptInDb.fromJson({
        'id': 'rec-1',
        'docNumber': 'REC-000001',
        'clientId': 'c1',
        'paymentMethod': 'card',
        'bankReference': 'REF-1',
        'bankAccountId': 'ba-1',
        'bankAccountSnapshot': snapshotJson,
        'total': 1000,
        'createdAt': 1,
      });

      expect(receipt.bankAccountId, 'ba-1');
      expect(receipt.bankAccountSnapshot!.bankCode, 'HN_BAC');

      final json = receipt.toJson();
      expect(json['bankAccountId'], 'ba-1');
      expect(json['bankAccountSnapshot'], snapshotJson);
    });
  });
}
