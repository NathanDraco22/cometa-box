import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

Future<void> _pumpEventQueue() async {
  for (var i = 0; i < 5; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

Future<List<RepoEvent<T>>> _collectEvents<T>(
  Stream<RepoEvent<T>> stream,
  Future<void> Function() action,
) async {
  final events = <RepoEvent<T>>[];
  final subscription = stream.listen(events.add);
  await action();
  await _pumpEventQueue();
  await subscription.cancel();
  return events;
}

void main() {
  setUp(() {
    TokenManager.instance.clear();
  });

  tearDown(() {
    TokenManager.instance.clear();
  });

  group('UsersRepository', () {
    test('getAllUsers parsea {count, data} y reenvía query params', () async {
      final dataSource = FakeUsersDataSource()
        ..listResult = [
          sampleUserJson,
          {...sampleUserJson, 'id': 'user-2', 'username': 'luis'},
        ];
      final repository = UsersRepository(dataSource);
      const params = UserQueryParams(search: 'a', limit: 10, offset: 20);

      final users = await repository.getAllUsers(params: params);

      expect(users.map((u) => u.id), ['user-1', 'user-2']);
      expect(dataSource.lastQueryParams, same(params));
    });

    test('searchUserByKeyword usa el filtro search', () async {
      final dataSource = FakeUsersDataSource();
      final repository = UsersRepository(dataSource);

      await repository.searchUserByKeyword('ana');

      expect(dataSource.lastQueryParams!.search, 'ana');
    });

    test(
      'create/update/delete notifican eventos y serializan el cuerpo',
      () async {
        final dataSource = FakeUsersDataSource()
          ..createResult = {...sampleUserJson, 'id': 'user-new'}
          ..updateResult = {...sampleUserJson, 'fullName': 'Ana Actualizada'};
        final repository = UsersRepository(dataSource);

        final createdEvents = await _collectEvents(
          repository.eventStream,
          () => repository.createUser(
            const CreateUser(username: 'ana', fullName: 'Ana', password: 'pw'),
          ),
        );
        expect(createdEvents.single, isA<RepoItemCreated<UserInDb>>());
        expect(
          (createdEvents.single as RepoItemCreated<UserInDb>).item.id,
          'user-new',
        );
        expect(dataSource.lastCreateBody!['password'], 'pw');
        expect(dataSource.lastCreateBody!['role'], UserRole.staff);

        final updatedEvents = await _collectEvents(
          repository.eventStream,
          () => repository.updateUserById(
            'user-1',
            const UpdateUser(fullName: 'Ana Actualizada'),
          ),
        );
        expect(updatedEvents.single, isA<RepoItemUpdated<UserInDb>>());
        expect(
          (updatedEvents.single as RepoItemUpdated<UserInDb>).item.fullName,
          'Ana Actualizada',
        );
        expect(dataSource.lastUpdateBody, {'fullName': 'Ana Actualizada'});

        final deletedEvents = await _collectEvents(
          repository.eventStream,
          () => repository.deleteUserById('user-1'),
        );
        expect(deletedEvents.single, isA<RepoItemDeleted<UserInDb>>());
        expect(
          (deletedEvents.single as RepoItemDeleted<UserInDb>).item.id,
          'user-1',
        );

        repository.disposeReactiveRepo();
      },
    );

    test('getById/update/delete devuelven null sin emitir eventos', () async {
      final dataSource = FakeUsersDataSource()
        ..getByIdReturnsNull = true
        ..updateReturnsNull = true
        ..deleteReturnsNull = true;
      final repository = UsersRepository(dataSource);
      final events = <RepoEvent<UserInDb>>[];
      final subscription = repository.eventStream.listen(events.add);

      expect(await repository.getUserById('x'), isNull);
      expect(
        await repository.updateUserById('x', const UpdateUser(fullName: 'X')),
        isNull,
      );
      expect(await repository.deleteUserById('x'), isNull);
      await _pumpEventQueue();

      expect(events, isEmpty);
      await subscription.cancel();
      repository.disposeReactiveRepo();
    });
  });

  group('ClientsRepository', () {
    test(
      'getAllClients parsea la lista y create/update/delete notifican',
      () async {
        final dataSource = FakeClientsDataSource()
          ..listResult = [
            sampleClientJson,
            {...sampleClientJson, 'id': 'client-2', 'fullName': 'Luis'},
          ]
          ..createResult = {...sampleClientJson, 'id': 'client-new'}
          ..updateResult = {...sampleClientJson, 'notes': 'Actualizado'};
        final repository = ClientsRepository(dataSource);

        final clients = await repository.getAllClients(
          params: const ClientQueryParams(search: 'mar'),
        );
        expect(clients.map((c) => c.id), ['client-1', 'client-2']);
        expect(dataSource.lastQueryParams!.search, 'mar');

        final created = await _collectEvents(
          repository.eventStream,
          () => repository.createClient(
            const CreateClient(fullName: 'María', phone: '555'),
          ),
        );
        expect(created.single, isA<RepoItemCreated<ClientInDb>>());
        expect(dataSource.lastCreateBody, {
          'fullName': 'María',
          'phone': '555',
          'email': null,
          'notes': null,
        });

        final updated = await _collectEvents(
          repository.eventStream,
          () => repository.updateClientById(
            'client-1',
            const UpdateClient(notes: 'Actualizado'),
          ),
        );
        expect(updated.single, isA<RepoItemUpdated<ClientInDb>>());
        expect(
          (updated.single as RepoItemUpdated<ClientInDb>).item.notes,
          'Actualizado',
        );
        expect(dataSource.lastUpdateBody, {'notes': 'Actualizado'});

        final deleted = await _collectEvents(
          repository.eventStream,
          () => repository.deleteClientById('client-1'),
        );
        expect(deleted.single, isA<RepoItemDeleted<ClientInDb>>());

        repository.disposeReactiveRepo();
      },
    );
  });

  group('AppointmentsRepository', () {
    test('getAllAppointments parsea la lista y reenvía filtros', () async {
      final dataSource = FakeAppointmentsDataSource()
        ..listResult = [
          sampleAppointmentJson,
          {...sampleAppointmentJson, 'id': 'appt-2'},
        ];
      final repository = AppointmentsRepository(dataSource);
      const params = AppointmentQueryParams(
        startFrom: -20131200000,
        startTo: 2000,
        expandRecurrence: true,
        status: AppointmentStatus.scheduled,
      );

      final appointments = await repository.getAllAppointments(params: params);

      expect(appointments.map((a) => a.id), ['appt-1', 'appt-2']);
      expect(dataSource.lastQueryParams, same(params));
      expect(dataSource.lastQueryParams!.toMap()['startFrom'], '-20131200000');
    });

    test('create/update/changeStatus/delete notifican eventos', () async {
      final dataSource = FakeAppointmentsDataSource()
        ..createResult = {...sampleAppointmentJson, 'id': 'appt-new'}
        ..updateResult = {
          ...sampleAppointmentJson,
          'status': AppointmentStatus.completed,
        }
        ..changeStatusResult = {
          ...sampleAppointmentJson,
          'status': AppointmentStatus.cancelled,
          'cancelledReason': 'Cliente canceló',
        };
      final repository = AppointmentsRepository(dataSource);

      final created = await _collectEvents(
        repository.eventStream,
        () => repository.createAppointment(
          const CreateAppointment(
            reason: 'Consulta',
            clientId: 'client-1',
            clientName: 'María',
            clientPhone: '555',
            assignedUserId: 'user-1',
            assignedUserName: 'Ana',
            createdByUserId: 'user-2',
            startAt: 1000,
            endAt: 2000,
          ),
        ),
      );
      expect(created.single, isA<RepoItemCreated<AppointmentInDb>>());
      expect(
        (created.single as RepoItemCreated<AppointmentInDb>).item.id,
        'appt-new',
      );
      expect(
        dataSource.lastCreateBody!['modality'],
        AppointmentModality.inPerson,
      );

      final updated = await _collectEvents(
        repository.eventStream,
        () => repository.updateAppointmentById(
          'appt-1',
          const UpdateAppointment(status: AppointmentStatus.completed),
        ),
      );
      expect(updated.single, isA<RepoItemUpdated<AppointmentInDb>>());
      expect(dataSource.lastUpdateBody, {
        'status': AppointmentStatus.completed,
      });

      final changed = await _collectEvents(
        repository.eventStream,
        () => repository.changeStatus(
          'appt-1',
          AppointmentStatus.cancelled,
          cancelledReason: 'Cliente canceló',
        ),
      );
      expect(changed.single, isA<RepoItemUpdated<AppointmentInDb>>());
      expect(
        (changed.single as RepoItemUpdated<AppointmentInDb>).item.status,
        AppointmentStatus.cancelled,
      );
      expect(dataSource.lastStatus, AppointmentStatus.cancelled);
      expect(dataSource.lastCancelledReason, 'Cliente canceló');

      final deleted = await _collectEvents(
        repository.eventStream,
        () => repository.deleteAppointmentById('appt-1'),
      );
      expect(deleted.single, isA<RepoItemDeleted<AppointmentInDb>>());

      repository.disposeReactiveRepo();
    });
  });

  group('AppointmentRequestsRepository', () {
    test(
      'getAllAppointmentRequests parsea la lista y reenvía filtros',
      () async {
        final dataSource = FakeAppointmentRequestsDataSource()
          ..listResult = [
            sampleAppointmentRequestJson,
            {...sampleAppointmentRequestJson, 'id': 'req-2'},
          ];
        final repository = AppointmentRequestsRepository(dataSource);
        const params = AppointmentRequestQueryParams(
          search: 'carlos',
          status: AppointmentRequestStatus.pending,
        );

        final requests = await repository.getAllAppointmentRequests(
          params: params,
        );

        expect(requests.map((r) => r.id), ['req-1', 'req-2']);
        expect(dataSource.lastQueryParams, same(params));
      },
    );

    test('create/update/delete notifican eventos', () async {
      final dataSource = FakeAppointmentRequestsDataSource()
        ..createResult = {...sampleAppointmentRequestJson, 'id': 'req-new'}
        ..updateResult = {
          ...sampleAppointmentRequestJson,
          'status': AppointmentRequestStatus.cancelled,
        };
      final repository = AppointmentRequestsRepository(dataSource);

      final created = await _collectEvents(
        repository.eventStream,
        () => repository.createAppointmentRequest(
          const CreateAppointmentRequest(
            requesterName: 'Carlos',
            phone: '555',
            reason: 'Consulta',
          ),
        ),
      );
      expect(created.single, isA<RepoItemCreated<AppointmentRequestInDb>>());
      expect(
        dataSource.lastCreateBody!['status'],
        AppointmentRequestStatus.pending,
      );

      final updated = await _collectEvents(
        repository.eventStream,
        () => repository.updateAppointmentRequestById(
          'req-1',
          const UpdateAppointmentRequest(
            status: AppointmentRequestStatus.cancelled,
          ),
        ),
      );
      expect(updated.single, isA<RepoItemUpdated<AppointmentRequestInDb>>());
      expect(dataSource.lastUpdateBody, {
        'status': AppointmentRequestStatus.cancelled,
      });

      final deleted = await _collectEvents(
        repository.eventStream,
        () => repository.deleteAppointmentRequestById('req-1'),
      );
      expect(deleted.single, isA<RepoItemDeleted<AppointmentRequestInDb>>());

      repository.disposeReactiveRepo();
    });

    test(
      'approve parsea el resultado anidado y emite la request aprobada',
      () async {
        final dataSource = FakeAppointmentRequestsDataSource();
        final repository = AppointmentRequestsRepository(dataSource);
        const request = ApproveAppointmentRequest(
          assignedUserId: 'user-1',
          startAt: 1000,
          endAt: 2000,
          rrule: 'FREQ=WEEKLY',
        );

        late ApproveAppointmentRequestResult result;
        final events = await _collectEvents(repository.eventStream, () async {
          result = await repository.approveAppointmentRequest('req-1', request);
        });

        expect(dataSource.lastApproveId, 'req-1');
        expect(dataSource.lastApproveRequest, same(request));
        expect(result.appointment.id, 'appt-1');
        expect(result.client.id, 'client-1');
        expect(result.request.id, 'req-1');
        expect(result.request.status, AppointmentRequestStatus.approved);

        final updatedEvent = events.firstWhere(
          (event) => event is RepoItemUpdated<AppointmentRequestInDb>,
        ) as RepoItemUpdated<AppointmentRequestInDb>;
        expect(updatedEvent.item.id, 'req-1');
        expect(updatedEvent.item.status, AppointmentRequestStatus.approved);

        repository.disposeReactiveRepo();
      },
    );

    test(
      'reject devuelve la solicitud rechazada y notifica el cambio',
      () async {
        final dataSource = FakeAppointmentRequestsDataSource();
        final repository = AppointmentRequestsRepository(dataSource);

        late AppointmentRequestInDb rejected;
        final events = await _collectEvents(repository.eventStream, () async {
          rejected = await repository.rejectAppointmentRequest(
            'req-1',
            const RejectAppointmentRequest(rejectionReason: 'Sin cupo'),
          );
        });

        expect(rejected.id, 'req-1');
        expect(rejected.status, AppointmentRequestStatus.rejected);
        expect(rejected.rejectionReason, 'Sin cupo');
        expect(dataSource.lastRejectId, 'req-1');
        expect(dataSource.lastRejectRequest!.rejectionReason, 'Sin cupo');

        final updatedEvent = events.firstWhere(
          (event) => event is RepoItemUpdated<AppointmentRequestInDb>,
        ) as RepoItemUpdated<AppointmentRequestInDb>;
        expect(updatedEvent.item.status, AppointmentRequestStatus.rejected);

        repository.disposeReactiveRepo();
      },
    );
  });

  group('AuthRepository', () {
    test('login guarda access y refresh token en TokenManager', () async {
      final dataSource = FakeAuthDataSource();
      final repository = AuthRepository(dataSource);
      const attempt = LoginAttempt(username: 'ana', password: 'secret');

      final response = await repository.login(attempt);

      expect(dataSource.lastLoginAttempt, same(attempt));
      expect(response.user.id, 'user-1');
      expect(response.token, 'access-token');
      expect(TokenManager.instance.accessToken, 'access-token');
      expect(TokenManager.instance.refreshToken, 'refresh-token');
      expect(repository.hasSession, isTrue);
    });

    test(
      'refreshToken usa el token guardado y actualiza ambos tokens',
      () async {
        final dataSource = FakeAuthDataSource();
        final repository = AuthRepository(dataSource);
        TokenManager.instance.setTokens(
          accessToken: 'viejo',
          refreshToken: 'refresh-viejo',
        );

        final response = await repository.refreshToken();

        expect(dataSource.lastRefreshRequest!.refreshToken, 'refresh-viejo');
        expect(response.token, 'access-token-2');
        expect(TokenManager.instance.accessToken, 'access-token-2');
        expect(TokenManager.instance.refreshToken, 'refresh-token-2');
      },
    );

    test('refreshToken explícito sobreescribe el guardado', () async {
      final dataSource = FakeAuthDataSource();
      final repository = AuthRepository(dataSource);
      TokenManager.instance.setTokens(
        accessToken: 'viejo',
        refreshToken: 'guardado',
      );

      await repository.refreshToken(refreshToken: 'explicito');

      expect(dataSource.lastRefreshRequest!.refreshToken, 'explicito');
    });

    test('refreshToken sin token disponible lanza ArgumentError', () async {
      final dataSource = FakeAuthDataSource();
      final repository = AuthRepository(dataSource);

      await expectLater(
        repository.refreshToken(),
        throwsA(isA<ArgumentError>()),
      );
      expect(dataSource.lastRefreshRequest, isNull);
    });

    test('logout limpia los tokens', () async {
      final dataSource = FakeAuthDataSource();
      final repository = AuthRepository(dataSource);
      TokenManager.instance.setTokens(
        accessToken: 'access',
        refreshToken: 'refresh',
      );

      repository.logout();

      expect(TokenManager.instance.accessToken, isNull);
      expect(TokenManager.instance.refreshToken, isNull);
      expect(repository.hasSession, isFalse);
    });

    test('checkUser envía el token y devuelve el estado', () async {
      final dataSource = FakeAuthDataSource()
        ..checkUserResult = {'status': 'inactive'};
      final repository = AuthRepository(dataSource);

      final response = await repository.checkUser('access-1');

      expect(dataSource.lastCheckRequest!.token, 'access-1');
      expect(response.status, 'inactive');
    });
  });
}
