import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

class _IntRepository with ReactiveRepository<int> {}

Future<void> _pumpEventQueue() async {
  // Los StreamController entregan eventos en microtasks.
  for (var i = 0; i < 5; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

void main() {
  group('ReactiveRepository', () {
    test('emite RepoItemCreated/Updated/Deleted con el item', () async {
      final repository = _IntRepository();
      final events = <RepoEvent<int>>[];
      final subscription = repository.eventStream.listen(events.add);

      repository.notifyItemCreated(1);
      repository.notifyItemUpdated(2);
      repository.notifyItemDeleted(3);
      await _pumpEventQueue();

      expect(events, hasLength(3));
      expect(events[0], isA<RepoItemCreated<int>>());
      expect((events[0] as RepoItemCreated<int>).item, 1);
      expect(events[1], isA<RepoItemUpdated<int>>());
      expect((events[1] as RepoItemUpdated<int>).item, 2);
      expect(events[2], isA<RepoItemDeleted<int>>());
      expect((events[2] as RepoItemDeleted<int>).item, 3);

      await subscription.cancel();
      repository.disposeReactiveRepo();
    });

    test(
      'disposeReactiveRepo cierra el stream y los notifiers no fallan',
      () async {
        final repository = _IntRepository();
        repository.disposeReactiveRepo();

        // El guard `isClosed` evita add() sobre un stream cerrado.
        expect(() => repository.notifyItemCreated(1), returnsNormally);
        expect(() => repository.notifyItemUpdated(2), returnsNormally);
        expect(() => repository.notifyItemDeleted(3), returnsNormally);

        await expectLater(repository.eventStream, emitsDone);
      },
    );

    test(
      'el stream es broadcast: varios consumidores reciben el evento',
      () async {
        final repository = _IntRepository();
        final first = <int>[];
        final second = <int>[];

        final sub1 = repository.eventStream.listen((event) {
          if (event is RepoItemCreated<int>) first.add(event.item);
        });
        final sub2 = repository.eventStream.listen((event) {
          if (event is RepoItemCreated<int>) second.add(event.item);
        });

        repository.notifyItemCreated(42);
        await _pumpEventQueue();

        expect(first, [42]);
        expect(second, [42]);

        await sub1.cancel();
        await sub2.cancel();
        repository.disposeReactiveRepo();
      },
    );
  });
}
