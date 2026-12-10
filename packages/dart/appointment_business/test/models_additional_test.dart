import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

void main() {
  group('UserInDb', () {
    test('fromJson aplica defaults cuando faltan campos opcionales', () {
      final user = UserInDb.fromJson({
        'id': 'user-1',
        'username': 'ana',
        'fullName': 'Ana',
        'createdAt': 1000,
      });

      expect(user.role, UserRole.staff);
      expect(user.accessLevel, 10);
      expect(user.canReceiveAppointments, isFalse);
      expect(user.isActive, isTrue);
      expect(user.searchPrefixes, isEmpty);
      expect(user.updatedAt, isNull);
      expect(user.isDeleted, isFalse);
      expect(user.email, isNull);
      expect(user.phone, isNull);
      expect(user.telegramChatId, isNull);
    });

    test('ignora password de entrada y no lo expone en toJson', () {
      final user = UserInDb.fromJson({
        'id': 'user-1',
        'username': 'ana',
        'fullName': 'Ana',
        'createdAt': 1000,
        'password': 'no-debe-filtrarse',
      });

      final json = user.toJson();
      expect(json.containsKey('password'), isFalse);
      expect(json.keys, {
        'username',
        'fullName',
        'email',
        'phone',
        'role',
        'accessLevel',
        'canReceiveAppointments',
        'telegramChatId',
        'defaultBranchId',
        'isActive',
        'id',
        'searchPrefixes',
        'createdAt',
        'updatedAt',
        'isDeleted',
      });
    });

    test('toJson conserva todos los campos del contrato', () {
      final user = UserInDb.fromJson({
        'id': 'user-1',
        'username': 'ana',
        'fullName': 'Ana Pérez',
        'email': 'ana@example.com',
        'phone': '555',
        'role': 'admin',
        'accessLevel': 100,
        'canReceiveAppointments': true,
        'telegramChatId': '123',
        'defaultBranchId': 'ORIGIN_BRANCH',
        'isActive': false,
        'searchPrefixes': ['a', 'an'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': true,
      });

      expect(user.toJson(), {
        'username': 'ana',
        'fullName': 'Ana Pérez',
        'email': 'ana@example.com',
        'phone': '555',
        'role': 'admin',
        'accessLevel': 100,
        'canReceiveAppointments': true,
        'telegramChatId': '123',
        'defaultBranchId': 'ORIGIN_BRANCH',
        'isActive': false,
        'id': 'user-1',
        'searchPrefixes': ['a', 'an'],
        'createdAt': 1000,
        'updatedAt': 2000,
        'isDeleted': true,
      });
    });
  });

  group('CreateUser / UpdateUser', () {
    test('CreateUser.toJson incluye password y todos los campos', () {
      const create = CreateUser(
        username: 'luis',
        fullName: 'Luis Soto',
        password: 'secret',
        email: 'luis@example.com',
        phone: '555',
        role: UserRole.admin,
        accessLevel: 50,
        canReceiveAppointments: true,
        telegramChatId: '999',
        isActive: false,
      );

      expect(create.toJson(), {
        'username': 'luis',
        'fullName': 'Luis Soto',
        'email': 'luis@example.com',
        'phone': '555',
        'role': UserRole.admin,
        'accessLevel': 50,
        'canReceiveAppointments': true,
        'telegramChatId': '999',
        'defaultBranchId': 'ORIGIN_BRANCH',
        'isActive': false,
        'password': 'secret',
      });
    });

    test('UpdateUser.toJson incluye todos los campos no nulos', () {
      const update = UpdateUser(
        username: 'luis2',
        fullName: 'Luis Actualizado',
        email: 'nuevo@example.com',
        phone: '777',
        password: 'nuevo-secret',
        role: UserRole.staff,
        accessLevel: 20,
        canReceiveAppointments: true,
        telegramChatId: '888',
        isActive: false,
      );

      expect(update.toJson(), {
        'username': 'luis2',
        'fullName': 'Luis Actualizado',
        'email': 'nuevo@example.com',
        'phone': '777',
        'password': 'nuevo-secret',
        'role': UserRole.staff,
        'accessLevel': 20,
        'canReceiveAppointments': true,
        'telegramChatId': '888',
        'isActive': false,
      });
    });

    test('UpdateUser vacío produce un mapa vacío (PATCH parcial)', () {
      expect(const UpdateUser().toJson(), isEmpty);
    });
  });

  group('ClientInDb / CreateClient / UpdateClient', () {
    test('ClientInDb.fromJson aplica defaults y toJson completo', () {
      final client = ClientInDb.fromJson({
        'id': 'client-1',
        'fullName': 'María',
        'phone': '555',
        'createdAt': 1000,
      });

      expect(client.email, isNull);
      expect(client.notes, isNull);
      expect(client.searchPrefixes, isEmpty);
      expect(client.updatedAt, isNull);
      expect(client.isDeleted, isFalse);
      expect(client.toJson(), {
        'fullName': 'María',
        'phone': '555',
        'email': null,
        'notes': null,
        'id': 'client-1',
        'searchPrefixes': <String>[],
        'createdAt': 1000,
        'updatedAt': null,
        'isDeleted': false,
      });
    });

    test('CreateClient.toJson y UpdateClient.toJson', () {
      const create = CreateClient(
        fullName: 'Pedro',
        phone: '555',
        email: 'pedro@example.com',
        notes: 'VIP',
      );
      expect(create.toJson(), {
        'fullName': 'Pedro',
        'phone': '555',
        'email': 'pedro@example.com',
        'notes': 'VIP',
      });

      const update = UpdateClient(
        fullName: 'Pedro 2',
        phone: '666',
        email: 'p2@example.com',
        notes: 'Actualizado',
      );
      expect(update.toJson(), {
        'fullName': 'Pedro 2',
        'phone': '666',
        'email': 'p2@example.com',
        'notes': 'Actualizado',
      });
      expect(const UpdateClient().toJson(), isEmpty);
    });
  });

  group('AppointmentInDb', () {
    test('fromJson aplica defaults cuando faltan opcionales', () {
      final appointment = AppointmentInDb.fromJson({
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
      });

      expect(appointment.modality, AppointmentModality.inPerson);
      expect(appointment.priority, AppointmentPriority.normal);
      expect(appointment.status, AppointmentStatus.scheduled);
      expect(appointment.recurrenceExceptionDates, isEmpty);
      expect(appointment.isRecurrenceException, isFalse);
      expect(appointment.rrule, isNull);
      expect(appointment.recurrenceSeriesId, isNull);
      expect(appointment.originalStartAt, isNull);
      expect(appointment.searchPrefixes, isEmpty);
      expect(appointment.updatedAt, isNull);
      expect(appointment.isDeleted, isFalse);
    });

    test('admite fechas de dominio negativas (anteriores a 1970)', () {
      const start = -20131200000;
      const end = -20127600000;
      const exceptionDate = -20130000000;

      final appointment = AppointmentInDb.fromJson({
        'id': 'appt-1',
        'reason': 'Consulta histórica',
        'clientId': 'client-1',
        'clientName': 'María',
        'clientPhone': '555',
        'assignedUserId': 'user-1',
        'assignedUserName': 'Ana',
        'createdByUserId': 'user-2',
        'startAt': start,
        'endAt': end,
        'originalStartAt': start,
        'recurrenceExceptionDates': [exceptionDate],
        'createdAt': 900,
      });

      expect(appointment.startAt, start);
      expect(appointment.endAt, end);
      expect(appointment.originalStartAt, start);
      expect(appointment.recurrenceExceptionDates, [exceptionDate]);

      final json = appointment.toJson();
      expect(json['startAt'], start);
      expect(json['endAt'], end);
      expect(json['originalStartAt'], start);
      expect(json['recurrenceExceptionDates'], [exceptionDate]);
    });

    test('toJson conserva recurrencia, excepciones y todos los campos', () {
      final appointment = AppointmentInDb.fromJson({
        'id': 'appt-1',
        'title': 'Consulta',
        'reason': 'Revisión',
        'serviceType': 'general',
        'modality': 'remote',
        'location': 'Zoom',
        'priority': 'urgent',
        'clientId': 'client-1',
        'clientName': 'María',
        'clientPhone': '555',
        'assignedUserId': 'user-1',
        'assignedUserName': 'Ana',
        'createdByUserId': 'user-2',
        'startAt': 1000,
        'endAt': 2000,
        'status': 'confirmed',
        'confirmedAt': 900,
        'cancelledReason': null,
        'notes': 'Nota',
        'internalNotes': 'Interna',
        'sourceRequestId': 'req-1',
        'rrule': 'FREQ=WEEKLY;COUNT=4',
        'recurrenceSeriesId': 'series-1',
        'recurrenceExceptionDates': [1500, 1800],
        'isRecurrenceException': true,
        'originalStartAt': 1200,
        'searchPrefixes': ['c'],
        'createdAt': 800,
        'updatedAt': 850,
        'isDeleted': true,
      });

      final json = appointment.toJson();
      expect(json['rrule'], 'FREQ=WEEKLY;COUNT=4');
      expect(json['recurrenceSeriesId'], 'series-1');
      expect(json['recurrenceExceptionDates'], [1500, 1800]);
      expect(json['isRecurrenceException'], isTrue);
      expect(json['originalStartAt'], 1200);
      expect(json['startAt'], 1000);
      expect(json['endAt'], 2000);
      expect(json['searchPrefixes'], ['c']);
      expect(json['isDeleted'], isTrue);
      expect(json.keys, {
        'title',
        'reason',
        'serviceType',
        'modality',
        'location',
        'priority',
        'clientId',
        'clientName',
        'clientPhone',
        'branchId',
        'assignedUserId',
        'assignedUserName',
        'createdByUserId',
        'startAt',
        'endAt',
        'status',
        'confirmedAt',
        'cancelledReason',
        'notes',
        'internalNotes',
        'sourceRequestId',
        'invoiceId',
        'rrule',
        'recurrenceSeriesId',
        'recurrenceExceptionDates',
        'isRecurrenceException',
        'originalStartAt',
        'id',
        'searchPrefixes',
        'createdAt',
        'updatedAt',
        'isDeleted',
      });
    });
  });

  group('CreateAppointment / UpdateAppointment', () {
    test('CreateAppointment.toJson incluye defaults y campos opcionales', () {
      const create = CreateAppointment(
        reason: 'Consulta',
        clientId: 'client-1',
        clientName: 'María',
        clientPhone: '555',
        assignedUserId: 'user-1',
        assignedUserName: 'Ana',
        createdByUserId: 'user-2',
        startAt: -20131200000,
        endAt: -20127600000,
        title: 'Histórica',
        serviceType: 'general',
        location: 'Sala 1',
        notes: 'Nota',
        internalNotes: 'Interna',
        sourceRequestId: 'req-1',
        rrule: 'FREQ=MONTHLY;COUNT=2',
        recurrenceSeriesId: 'series-1',
        recurrenceExceptionDates: [-20130000000],
        isRecurrenceException: true,
        originalStartAt: -20131200000,
      );

      final json = create.toJson();
      expect(json['modality'], AppointmentModality.inPerson);
      expect(json['priority'], AppointmentPriority.normal);
      expect(json['status'], AppointmentStatus.scheduled);
      expect(json['startAt'], -20131200000);
      expect(json['endAt'], -20127600000);
      expect(json['title'], 'Histórica');
      expect(json['rrule'], 'FREQ=MONTHLY;COUNT=2');
      expect(json['recurrenceExceptionDates'], [-20130000000]);
      expect(json['isRecurrenceException'], isTrue);
      expect(json['originalStartAt'], -20131200000);
    });

    test('UpdateAppointment.toJson omite nulls e incluye negativos', () {
      const update = UpdateAppointment(
        title: 'Nuevo',
        reason: 'Motivo',
        serviceType: 'otro',
        modality: AppointmentModality.remote,
        location: 'Online',
        priority: AppointmentPriority.urgent,
        clientId: 'client-2',
        clientName: 'Luis',
        clientPhone: '666',
        assignedUserId: 'user-3',
        assignedUserName: 'Pedro',
        createdByUserId: 'user-4',
        startAt: -20131200000,
        endAt: -20127600000,
        status: AppointmentStatus.cancelled,
        confirmedAt: 0,
        cancelledReason: 'Cliente canceló',
        notes: 'Nota',
        internalNotes: 'Interna',
        sourceRequestId: 'req-2',
        rrule: 'FREQ=DAILY',
        recurrenceSeriesId: 'series-2',
        recurrenceExceptionDates: [-20130000000],
        isRecurrenceException: false,
        originalStartAt: -20131200000,
      );

      expect(update.toJson(), {
        'title': 'Nuevo',
        'reason': 'Motivo',
        'serviceType': 'otro',
        'modality': AppointmentModality.remote,
        'location': 'Online',
        'priority': AppointmentPriority.urgent,
        'clientId': 'client-2',
        'clientName': 'Luis',
        'clientPhone': '666',
        'assignedUserId': 'user-3',
        'assignedUserName': 'Pedro',
        'createdByUserId': 'user-4',
        'startAt': -20131200000,
        'endAt': -20127600000,
        'status': AppointmentStatus.cancelled,
        'confirmedAt': 0,
        'cancelledReason': 'Cliente canceló',
        'notes': 'Nota',
        'internalNotes': 'Interna',
        'sourceRequestId': 'req-2',
        'rrule': 'FREQ=DAILY',
        'recurrenceSeriesId': 'series-2',
        'recurrenceExceptionDates': [-20130000000],
        'isRecurrenceException': false,
        'originalStartAt': -20131200000,
      });
      expect(const UpdateAppointment().toJson(), isEmpty);
    });
  });

  group('AppointmentRequestInDb', () {
    test('fromJson aplica defaults y toJson completo', () {
      final request = AppointmentRequestInDb.fromJson({
        'id': 'req-1',
        'requesterName': 'Carlos',
        'phone': '555',
        'reason': 'Consulta',
        'createdAt': 900,
      });

      expect(request.status, AppointmentRequestStatus.pending);
      expect(request.preferredStartAt, isNull);
      expect(request.preferredUserId, isNull);
      expect(request.resolvedAppointmentId, isNull);
      expect(request.resolvedClientId, isNull);
      expect(request.resolvedByUserId, isNull);
      expect(request.resolvedAt, isNull);
      expect(request.rejectionReason, isNull);
      expect(request.searchPrefixes, isEmpty);
      expect(request.isDeleted, isFalse);

      expect(request.toJson(), {
        'requesterName': 'Carlos',
        'phone': '555',
        'reason': 'Consulta',
        'branchId': 'ORIGIN_BRANCH',
        'preferredStartAt': null,
        'preferredUserId': null,
        'status': AppointmentRequestStatus.pending,
        'resolvedAppointmentId': null,
        'resolvedClientId': null,
        'resolvedByUserId': null,
        'resolvedAt': null,
        'rejectionReason': null,
        'id': 'req-1',
        'searchPrefixes': <String>[],
        'createdAt': 900,
        'updatedAt': null,
        'isDeleted': false,
      });
    });

    test('admite fechas preferidas/resueltas negativas', () {
      final request = AppointmentRequestInDb.fromJson({
        'id': 'req-1',
        'requesterName': 'Carlos',
        'phone': '555',
        'reason': 'Consulta',
        'branchId': 'ORIGIN_BRANCH',
        'preferredStartAt': -20131200000,
        'resolvedAt': -20130000000,
        'createdAt': 900,
      });

      expect(request.preferredStartAt, -20131200000);
      expect(request.resolvedAt, -20130000000);

      final json = request.toJson();
      expect(json['preferredStartAt'], -20131200000);
      expect(json['resolvedAt'], -20130000000);
    });
  });

  group('CreateAppointmentRequest / UpdateAppointmentRequest', () {
    test('Create toJson incluye defaults y opcionales', () {
      const create = CreateAppointmentRequest(
        requesterName: 'Carlos',
        phone: '555',
        reason: 'Consulta',
        preferredStartAt: -20131200000,
        preferredUserId: 'user-1',
        status: AppointmentRequestStatus.pending,
        resolvedAppointmentId: 'appt-1',
        resolvedClientId: 'client-1',
        resolvedByUserId: 'user-2',
        resolvedAt: -20130000000,
        rejectionReason: null,
      );

      expect(create.toJson(), {
        'requesterName': 'Carlos',
        'phone': '555',
        'reason': 'Consulta',
        'branchId': 'ORIGIN_BRANCH',
        'preferredStartAt': -20131200000,
        'preferredUserId': 'user-1',
        'status': AppointmentRequestStatus.pending,
        'resolvedAppointmentId': 'appt-1',
        'resolvedClientId': 'client-1',
        'resolvedByUserId': 'user-2',
        'resolvedAt': -20130000000,
        'rejectionReason': null,
      });
    });

    test('Update toJson omite nulls e incluye negativos', () {
      const update = UpdateAppointmentRequest(
        requesterName: 'Carlos 2',
        phone: '666',
        reason: 'Nuevo motivo',
        preferredStartAt: -20131200000,
        preferredUserId: 'user-2',
        status: AppointmentRequestStatus.approved,
        resolvedAppointmentId: 'appt-2',
        resolvedClientId: 'client-2',
        resolvedByUserId: 'user-3',
        resolvedAt: -20130000000,
        rejectionReason: 'Motivo',
      );

      expect(update.toJson(), {
        'requesterName': 'Carlos 2',
        'phone': '666',
        'reason': 'Nuevo motivo',
        'preferredStartAt': -20131200000,
        'preferredUserId': 'user-2',
        'status': AppointmentRequestStatus.approved,
        'resolvedAppointmentId': 'appt-2',
        'resolvedClientId': 'client-2',
        'resolvedByUserId': 'user-3',
        'resolvedAt': -20130000000,
        'rejectionReason': 'Motivo',
      });
      expect(const UpdateAppointmentRequest().toJson(), isEmpty);
    });
  });

  group('Approve / Reject / Result', () {
    test('ApproveAppointmentRequest solo exige los tres campos base', () {
      const approve = ApproveAppointmentRequest(
        assignedUserId: 'user-1',
        startAt: 1000,
        endAt: 2000,
      );

      expect(approve.toJson(), {
        'assignedUserId': 'user-1',
        'startAt': 1000,
        'endAt': 2000,
      });
    });

    test('ApproveAppointmentRequest incluye todos los opcionales', () {
      const approve = ApproveAppointmentRequest(
        assignedUserId: 'user-1',
        startAt: -20131200000,
        endAt: -20127600000,
        clientId: 'client-1',
        title: 'Título',
        serviceType: 'general',
        modality: AppointmentModality.remote,
        location: 'Online',
        priority: AppointmentPriority.urgent,
        notes: 'Nota',
        internalNotes: 'Interna',
        rrule: 'FREQ=WEEKLY',
        recurrenceSeriesId: 'series-1',
        recurrenceExceptionDates: [-20130000000],
        isRecurrenceException: true,
        originalStartAt: -20131200000,
      );

      expect(approve.toJson(), {
        'assignedUserId': 'user-1',
        'startAt': -20131200000,
        'endAt': -20127600000,
        'clientId': 'client-1',
        'title': 'Título',
        'serviceType': 'general',
        'modality': AppointmentModality.remote,
        'location': 'Online',
        'priority': AppointmentPriority.urgent,
        'notes': 'Nota',
        'internalNotes': 'Interna',
        'rrule': 'FREQ=WEEKLY',
        'recurrenceSeriesId': 'series-1',
        'recurrenceExceptionDates': [-20130000000],
        'isRecurrenceException': true,
        'originalStartAt': -20131200000,
      });
    });

    test('RejectAppointmentRequest.toJson', () {
      const reject = RejectAppointmentRequest(rejectionReason: 'Sin cupo');
      expect(reject.toJson(), {'rejectionReason': 'Sin cupo'});
    });

    test(
      'ApproveAppointmentRequestResult anida appointment/client/request',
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
            'startAt': -20131200000,
            'endAt': -20127600000,
            'rrule': 'FREQ=WEEKLY',
            'recurrenceExceptionDates': [-20130000000],
            'isRecurrenceException': true,
            'originalStartAt': -20131200000,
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
        expect(result.appointment.startAt, -20131200000);
        expect(result.appointment.rrule, 'FREQ=WEEKLY');
        expect(result.client.id, 'client-1');
        expect(result.request.id, 'req-1');
        expect(result.request.status, AppointmentRequestStatus.approved);
      },
    );
  });
}
