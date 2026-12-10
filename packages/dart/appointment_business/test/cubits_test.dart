import 'dart:async';

import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

Future<void> _pumpEventQueue() async {
  for (var i = 0; i < 5; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

/// Escucha el stream del cubit mientras se ejecuta [action].
Future<List<S>> _collectStates<S>(
  Cubit<S> cubit,
  Future<void> Function() action,
) async {
  final states = <S>[];
  final subscription = cubit.stream.listen(states.add);
  await action();
  await _pumpEventQueue();
  await subscription.cancel();
  return states;
}

/// Repositorio espiado para verificar que `ReadCubit.close()` cancela la
/// suscripción al `eventStream`.
class _SpyUsersRepository extends UsersRepository {
  _SpyUsersRepository(super.usersDataSource);

  final _controller = StreamController<RepoEvent<UserInDb>>.broadcast();

  @override
  Stream<RepoEvent<UserInDb>> get eventStream => _controller.stream;

  bool get hasListener => _controller.hasListener;

  Future<void> closeSpy() => _controller.close();
}

void main() {
  group('ReadUserCubit', () {
    test('estado inicial y getAll emite Loading -> Success', () async {
      final dataSource = FakeUsersDataSource()
        ..listResult = [
          sampleUserJson,
          {...sampleUserJson, 'id': 'user-2', 'username': 'luis'},
        ];
      final repository = UsersRepository(dataSource);
      final cubit = ReadUserCubit(repository);

      expect(cubit.state, isA<ReadUserInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadUserLoading,
        ReadUserSuccess,
      ]);
      final success = states.last as ReadUserSuccess;
      expect(success.items.map((u) => u.id), ['user-1', 'user-2']);
      expect(success.newItems, isEmpty);
      expect(success.updatedItems, isEmpty);
      expect(success.deletedItems, isEmpty);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getAll con estado Success emite Refreshing -> Success', () async {
      final dataSource = FakeUsersDataSource();
      final repository = UsersRepository(dataSource);
      final cubit = ReadUserCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadUserRefreshing,
        ReadUserSuccess,
      ]);
      expect((states.first as ReadUserRefreshing).items, hasLength(1));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('reacciona a created/updated/deleted sin refetch', () async {
      final dataSource = FakeUsersDataSource();
      final repository = UsersRepository(dataSource);
      final cubit = ReadUserCubit(repository);

      await cubit.getAll();
      await _pumpEventQueue();

      final created = UserInDb.fromJson({
        ...sampleUserJson,
        'id': 'user-new',
        'username': 'nuevo',
      });
      repository.notifyItemCreated(created);
      await _pumpEventQueue();

      var success = cubit.state as ReadUserSuccess;
      expect(success.items.first.id, 'user-new');
      expect(success.newItems.map((u) => u.id), ['user-new']);

      final updated = UserInDb.fromJson({
        ...sampleUserJson,
        'id': 'user-1',
        'fullName': 'Ana Actualizada',
      });
      repository.notifyItemUpdated(updated);
      await _pumpEventQueue();

      success = cubit.state as ReadUserSuccess;
      expect(
        success.items.firstWhere((u) => u.id == 'user-1').fullName,
        'Ana Actualizada',
      );
      expect(success.updatedItems.map((u) => u.id), ['user-1']);

      repository.notifyItemDeleted(updated);
      await _pumpEventQueue();

      success = cubit.state as ReadUserSuccess;
      expect(success.items.map((u) => u.id), contains('user-1'));
      expect(success.deletedItems.map((u) => u.id), ['user-1']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById emite Loading -> Success y Error si no existe', () async {
      final dataSource = FakeUsersDataSource();
      final repository = UsersRepository(dataSource);
      final cubit = ReadUserCubit(repository);

      final found = await _collectStates(cubit, () => cubit.getById('user-1'));
      expect(found.map((s) => s.runtimeType), [
        ReadUserLoading,
        ReadUserSuccess,
      ]);
      expect((found.last as ReadUserSuccess).items.single.id, 'user-1');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('desconocido'),
      );
      expect(missing.map((s) => s.runtimeType), [
        ReadUserLoading,
        ReadUserError,
      ]);
      final error = missing.last as ReadUserError;
      expect(error.error.code, 'USER_NOT_FOUND');
      expect(error.message, defaultErrorMessages['USER_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('close cancela la suscripción al eventStream', () async {
      final spy = _SpyUsersRepository(FakeUsersDataSource());
      final cubit = ReadUserCubit(spy);

      expect(spy.hasListener, isTrue);

      await cubit.close();
      await _pumpEventQueue();

      expect(spy.hasListener, isFalse);
      await spy.closeSpy();
    });
  });

  group('ReadClientCubit', () {
    test('getAll parsea la lista y reacciona a created', () async {
      final dataSource = FakeClientsDataSource()
        ..listResult = [
          sampleClientJson,
          {...sampleClientJson, 'id': 'client-2', 'fullName': 'Luis'},
        ];
      final repository = ClientsRepository(dataSource);
      final cubit = ReadClientCubit(repository);

      expect(cubit.state, isA<ReadClientInitial>());
      final states = await _collectStates(cubit, cubit.getAll);
      expect(states.map((s) => s.runtimeType), [
        ReadClientLoading,
        ReadClientSuccess,
      ]);
      expect((states.last as ReadClientSuccess).items, hasLength(2));

      final created = ClientInDb.fromJson({
        ...sampleClientJson,
        'id': 'client-3',
      });
      repository.notifyItemCreated(created);
      await _pumpEventQueue();

      final success = cubit.state as ReadClientSuccess;
      expect(success.items.first.id, 'client-3');
      expect(success.newItems.single.id, 'client-3');

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('ReadAppointmentCubit', () {
    test('getAll parsea la lista y reacciona a updated', () async {
      final dataSource = FakeAppointmentsDataSource();
      final repository = AppointmentsRepository(dataSource);
      final cubit = ReadAppointmentCubit(repository);

      expect(cubit.state, isA<ReadAppointmentInitial>());
      final states = await _collectStates(cubit, cubit.getAll);
      expect(states.map((s) => s.runtimeType), [
        ReadAppointmentLoading,
        ReadAppointmentSuccess,
      ]);

      final updated = AppointmentInDb.fromJson({
        ...sampleAppointmentJson,
        'status': 'completed',
      });
      repository.notifyItemUpdated(updated);
      await _pumpEventQueue();

      final success = cubit.state as ReadAppointmentSuccess;
      expect(success.items.single.status, AppointmentStatus.completed);
      expect(success.updatedItems.single.id, 'appt-1');

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('ReadAppointmentRequestCubit', () {
    test('getAll parsea la lista y reacciona a deleted', () async {
      final dataSource = FakeAppointmentRequestsDataSource();
      final repository = AppointmentRequestsRepository(dataSource);
      final cubit = ReadAppointmentRequestCubit(repository);

      expect(cubit.state, isA<ReadAppointmentRequestInitial>());
      final states = await _collectStates(cubit, cubit.getAll);
      expect(states.map((s) => s.runtimeType), [
        ReadAppointmentRequestLoading,
        ReadAppointmentRequestSuccess,
      ]);

      final deleted = AppointmentRequestInDb.fromJson(
        sampleAppointmentRequestJson,
      );
      repository.notifyItemDeleted(deleted);
      await _pumpEventQueue();

      final success = cubit.state as ReadAppointmentRequestSuccess;
      expect(success.deletedItems.single.id, 'req-1');

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteUserCubit', () {
    test('create emite Writing -> Created -> Initial', () async {
      final dataSource = FakeUsersDataSource()
        ..createResult = {
          ...sampleUserJson,
          'id': 'user-new',
          'username': 'nuevo',
          'fullName': 'Nuevo Usuario',
        };
      final repository = UsersRepository(dataSource);
      final cubit = WriteUserCubit(repository);

      const create = CreateUser(
        username: 'nuevo',
        fullName: 'Nuevo Usuario',
        password: 'secret',
        canReceiveAppointments: true,
      );

      final states = await _collectStates(cubit, () => cubit.create(create));

      expect(states.map((s) => s.runtimeType), [
        WritingUser,
        UserCreated,
        WriteUserInitial,
      ]);
      expect((states[1] as UserCreated).item.id, 'user-new');
      expect(dataSource.lastCreateBody, create.toJson());
      expect(dataSource.lastCreateBody!['password'], 'secret');
      expect(dataSource.lastCreateBody!['canReceiveAppointments'], isTrue);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test(
      'update emite Writing -> Updated -> Initial y envía solo cambios',
      () async {
        final dataSource = FakeUsersDataSource()
          ..updateResult = {...sampleUserJson, 'fullName': 'Ana Actualizada'};
        final repository = UsersRepository(dataSource);
        final cubit = WriteUserCubit(repository);

        const update = UpdateUser(fullName: 'Ana Actualizada');

        final states = await _collectStates(
          cubit,
          () => cubit.update('user-1', update),
        );

        expect(states.map((s) => s.runtimeType), [
          WritingUser,
          UserUpdated,
          WriteUserInitial,
        ]);
        expect((states[1] as UserUpdated).item.fullName, 'Ana Actualizada');
        expect(dataSource.lastUpdateBody, {'fullName': 'Ana Actualizada'});

        await cubit.close();
        repository.disposeReactiveRepo();
      },
    );

    test('delete emite Writing -> Deleted -> Initial', () async {
      final dataSource = FakeUsersDataSource();
      final repository = UsersRepository(dataSource);
      final cubit = WriteUserCubit(repository);

      final states = await _collectStates(cubit, () => cubit.delete('user-1'));

      expect(states.map((s) => s.runtimeType), [
        WritingUser,
        UserDeleted,
        WriteUserInitial,
      ]);
      expect((states[1] as UserDeleted).item.id, 'user-1');

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('update de un id inexistente emite Error', () async {
      final dataSource = FakeUsersDataSource()..updateReturnsNull = true;
      final repository = UsersRepository(dataSource);
      final cubit = WriteUserCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.update('missing', const UpdateUser(fullName: 'X')),
      );

      expect(states.map((s) => s.runtimeType), [WritingUser, WriteUserError]);
      final error = states.last as WriteUserError;
      expect(error.error.code, 'USER_NOT_FOUND');
      expect(error.message, defaultErrorMessages['USER_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('error del datasource se traduce a WriteUserError', () async {
      final dataSource = FakeUsersDataSource()..createError = Exception('boom');
      final repository = UsersRepository(dataSource);
      final cubit = WriteUserCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(
          const CreateUser(username: 'x', fullName: 'X', password: 'p'),
        ),
      );

      expect(states.map((s) => s.runtimeType), [WritingUser, WriteUserError]);
      final error = states.last as WriteUserError;
      expect(error.error.code, 'UNKNOWN_ERROR');
      expect(error.error.detail, contains('boom'));
      expect(error.message, defaultErrorMessages['UNKNOWN_ERROR']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteClientCubit', () {
    test('create/update/delete resetean a Initial', () async {
      final dataSource = FakeClientsDataSource()
        ..createResult = {...sampleClientJson, 'id': 'client-new'}
        ..updateResult = {...sampleClientJson, 'notes': 'Actualizado'};
      final repository = ClientsRepository(dataSource);
      final cubit = WriteClientCubit(repository);

      final created = await _collectStates(
        cubit,
        () => cubit.create(const CreateClient(fullName: 'María', phone: '555')),
      );
      expect(created.map((s) => s.runtimeType), [
        WritingClient,
        ClientCreated,
        WriteClientInitial,
      ]);

      final updated = await _collectStates(
        cubit,
        () =>
            cubit.update('client-1', const UpdateClient(notes: 'Actualizado')),
      );
      expect(updated.map((s) => s.runtimeType), [
        WritingClient,
        ClientUpdated,
        WriteClientInitial,
      ]);

      final deleted = await _collectStates(
        cubit,
        () => cubit.delete('client-1'),
      );
      expect(deleted.map((s) => s.runtimeType), [
        WritingClient,
        ClientDeleted,
        WriteClientInitial,
      ]);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteAppointmentCubit', () {
    test('create/update/delete resetean a Initial', () async {
      final dataSource = FakeAppointmentsDataSource()
        ..createResult = {...sampleAppointmentJson, 'id': 'appt-new'}
        ..updateResult = {
          ...sampleAppointmentJson,
          'status': AppointmentStatus.cancelled,
        };
      final repository = AppointmentsRepository(dataSource);
      final cubit = WriteAppointmentCubit(repository);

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

      final created = await _collectStates(cubit, () => cubit.create(create));
      expect(created.map((s) => s.runtimeType), [
        WritingAppointment,
        AppointmentCreated,
        WriteAppointmentInitial,
      ]);

      final updated = await _collectStates(
        cubit,
        () => cubit.update(
          'appt-1',
          const UpdateAppointment(status: AppointmentStatus.cancelled),
        ),
      );
      expect(updated.map((s) => s.runtimeType), [
        WritingAppointment,
        AppointmentUpdated,
        WriteAppointmentInitial,
      ]);

      final deleted = await _collectStates(cubit, () => cubit.delete('appt-1'));
      expect(deleted.map((s) => s.runtimeType), [
        WritingAppointment,
        AppointmentDeleted,
        WriteAppointmentInitial,
      ]);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable del mapa', () async {
      final dataSource = FakeAppointmentsDataSource()
        ..createError = BadRequestException({
          'code': 'APPOINTMENT_OVERLAP',
          'reason': 'Ya existe una cita en ese horario',
          'detail': 'APPOINTMENT_OVERLAP: Ya existe una cita en ese horario',
        }, 400);
      final repository = AppointmentsRepository(dataSource);
      final cubit = WriteAppointmentCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(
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

      expect(states.map((s) => s.runtimeType), [
        WritingAppointment,
        WriteAppointmentError,
      ]);
      final error = states.last as WriteAppointmentError;
      expect(error.error.code, 'APPOINTMENT_OVERLAP');
      expect(error.message, defaultErrorMessages['APPOINTMENT_OVERLAP']);
      expect(error.message, isNot(contains('APPOINTMENT_OVERLAP')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteAppointmentRequestCubit', () {
    test('create/update/delete resetean a Initial', () async {
      final dataSource = FakeAppointmentRequestsDataSource()
        ..createResult = {...sampleAppointmentRequestJson, 'id': 'req-new'}
        ..updateResult = {
          ...sampleAppointmentRequestJson,
          'status': AppointmentRequestStatus.cancelled,
        };
      final repository = AppointmentRequestsRepository(dataSource);
      final cubit = WriteAppointmentRequestCubit(repository);

      final created = await _collectStates(
        cubit,
        () => cubit.create(
          const CreateAppointmentRequest(
            requesterName: 'Carlos',
            phone: '555',
            reason: 'Consulta',
          ),
        ),
      );
      expect(created.map((s) => s.runtimeType), [
        WritingAppointmentRequest,
        AppointmentRequestCreated,
        WriteAppointmentRequestInitial,
      ]);

      final updated = await _collectStates(
        cubit,
        () => cubit.update(
          'req-1',
          const UpdateAppointmentRequest(
            status: AppointmentRequestStatus.cancelled,
          ),
        ),
      );
      expect(updated.map((s) => s.runtimeType), [
        WritingAppointmentRequest,
        AppointmentRequestUpdated,
        WriteAppointmentRequestInitial,
      ]);

      final deleted = await _collectStates(cubit, () => cubit.delete('req-1'));
      expect(deleted.map((s) => s.runtimeType), [
        WritingAppointmentRequest,
        AppointmentRequestDeleted,
        WriteAppointmentRequestInitial,
      ]);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('approve emite Writing -> Approved -> Initial', () async {
      final dataSource = FakeAppointmentRequestsDataSource();
      final repository = AppointmentRequestsRepository(dataSource);
      final cubit = WriteAppointmentRequestCubit(repository);

      const request = ApproveAppointmentRequest(
        assignedUserId: 'user-1',
        startAt: 1000,
        endAt: 2000,
      );

      final states = await _collectStates(
        cubit,
        () => cubit.approve('req-1', request),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingAppointmentRequest,
        AppointmentRequestApproved,
        WriteAppointmentRequestInitial,
      ]);
      final approved = (states[1] as AppointmentRequestApproved).result;
      expect(approved.appointment.id, 'appt-1');
      expect(approved.client.id, 'client-1');
      expect(approved.request.status, AppointmentRequestStatus.approved);
      expect(dataSource.lastApproveId, 'req-1');
      expect(dataSource.lastApproveRequest, same(request));

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('reject emite Writing -> Rejected -> Initial', () async {
      final dataSource = FakeAppointmentRequestsDataSource();
      final repository = AppointmentRequestsRepository(dataSource);
      final cubit = WriteAppointmentRequestCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.reject('req-1', 'Sin cupo'),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingAppointmentRequest,
        AppointmentRequestRejected,
        WriteAppointmentRequestInitial,
      ]);
      final rejected = (states[1] as AppointmentRequestRejected).item;
      expect(rejected.status, AppointmentRequestStatus.rejected);
      expect(rejected.rejectionReason, 'Sin cupo');
      expect(dataSource.lastRejectRequest!.rejectionReason, 'Sin cupo');

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test(
      'error de approve se traduce a WriteAppointmentRequestError',
      () async {
        final dataSource = FakeAppointmentRequestsDataSource()
          ..approveError = Exception('conflicto');
        final repository = AppointmentRequestsRepository(dataSource);
        final cubit = WriteAppointmentRequestCubit(repository);

        final states = await _collectStates(
          cubit,
          () => cubit.approve(
            'req-1',
            const ApproveAppointmentRequest(
              assignedUserId: 'user-1',
              startAt: 1000,
              endAt: 2000,
            ),
          ),
        );

        expect(states.map((s) => s.runtimeType), [
          WritingAppointmentRequest,
          WriteAppointmentRequestError,
        ]);
        final error = states.last as WriteAppointmentRequestError;
        expect(error.error.code, 'UNKNOWN_ERROR');
        expect(error.error.detail, contains('conflicto'));
        expect(error.message, defaultErrorMessages['UNKNOWN_ERROR']);

        await cubit.close();
        repository.disposeReactiveRepo();
      },
    );
  });
}
