import 'package:appointment_business/appointment_business.dart';
import 'package:bloc/bloc.dart';
import 'package:test/test.dart';

import 'support/fakes.dart';

final Map<String, dynamic> sampleProductJson = <String, dynamic>{
  'id': 'product-1',
  'name': 'Crema hidratante',
  'description': 'Crema para el cuerpo',
  'code': 'P001',
  'altCode': '7501234567890',
  'productType': 'item',
  'brandName': 'Natural',
  'unitName': 'unidad',
  'categoryName': 'Cremas',
  'tags': ['piel', 'hidratante'],
  'hasIva': true,
  'isActive': true,
  'durationMinutes': 15,
  'mainImage': 'https://cdn.example.com/main.jpg',
  'extraImages': ['https://cdn.example.com/extra.jpg'],
  'account': {
    'cost': 100,
    'quantity': 20,
    'price1': 200,
    'price2': 180,
    'price3': 160,
  },
  'searchPrefixes': ['c', 'cr', 'cre'],
  'createdAt': 1700000000000,
  'updatedAt': 1700000001000,
  'isDeleted': false,
};

Future<void> _pumpEventQueue() async {
  for (var i = 0; i < 5; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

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

class FakeProductsDataSource extends FakeHttpService
    implements ProductsDataSource {
  List<Map<String, dynamic>> listResult = [sampleProductJson];
  List<Map<String, dynamic>> searchResult = [sampleProductJson];
  List<Map<String, dynamic>> byIdsResult = [sampleProductJson];

  Map<String, dynamic>? getByIdResult;
  Map<String, dynamic>? createResult;
  Map<String, dynamic>? updateResult;
  Map<String, dynamic>? adjustResult;
  Map<String, dynamic>? deleteResult;

  Object? createError;
  Object? updateError;
  Object? deleteError;
  Object? listError;
  Object? searchError;
  Object? adjustError;

  bool getByIdReturnsNull = false;
  bool updateReturnsNull = false;
  bool deleteReturnsNull = false;

  ProductQueryParams? lastQueryParams;
  String? lastSearchKeyword;
  String? lastSearchProductType;
  bool? lastSearchOnlyInventory;
  List<String>? lastIds;
  Map<String, dynamic>? lastCreateBody;
  Map<String, dynamic>? lastUpdateBody;
  String? lastAdjustId;
  int? lastAdjustDelta;

  @override
  Future<Map<String, dynamic>> createProduct(
    Map<String, dynamic> product,
  ) async {
    lastCreateBody = product;
    if (createError != null) throw createError!;
    return createResult ??
        {'id': 'product-created', 'createdAt': 1, ...product};
  }

  @override
  Future<Map<String, dynamic>> getAllProducts({
    ProductQueryParams? params,
  }) async {
    lastQueryParams = params;
    if (listError != null) throw listError!;
    return {'count': listResult.length, 'data': listResult};
  }

  @override
  Future<Map<String, dynamic>> searchProducts(
    String keyword, {
    String? productType,
    bool? onlyInventory,
  }) async {
    lastSearchKeyword = keyword;
    lastSearchProductType = productType;
    lastSearchOnlyInventory = onlyInventory;
    if (searchError != null) throw searchError!;
    return {'count': searchResult.length, 'data': searchResult};
  }

  @override
  Future<Map<String, dynamic>> getProductsByIds(List<String> ids) async {
    lastIds = ids;
    return {'count': byIdsResult.length, 'data': byIdsResult};
  }

  @override
  Future<Map<String, dynamic>?> getProductById(String productId) async {
    if (getByIdReturnsNull) return null;
    return getByIdResult ?? sampleProductJson;
  }

  @override
  Future<Map<String, dynamic>?> updateProductById(
    String productId,
    Map<String, dynamic> product,
  ) async {
    lastUpdateBody = product;
    if (updateError != null) throw updateError!;
    if (updateReturnsNull) return null;
    return updateResult ?? {'createdAt': 1, ...sampleProductJson, ...product};
  }

  @override
  Future<Map<String, dynamic>> adjustStock(String productId, int delta) async {
    lastAdjustId = productId;
    lastAdjustDelta = delta;
    if (adjustError != null) throw adjustError!;
    if (adjustResult != null) return adjustResult!;

    final account = Map<String, dynamic>.from(
      sampleProductJson['account'] as Map<String, dynamic>,
    );
    account['quantity'] = (account['quantity'] as int) + delta;
    return {...sampleProductJson, 'account': account};
  }

  @override
  Future<Map<String, dynamic>?> deleteProductById(String productId) async {
    if (deleteError != null) throw deleteError!;
    if (deleteReturnsNull) return null;
    return deleteResult ?? sampleProductJson;
  }
}

void main() {
  group('ReadProductCubit', () {
    test('estado inicial y getAll emite Loading -> Success', () async {
      final dataSource = FakeProductsDataSource()
        ..listResult = [
          sampleProductJson,
          {...sampleProductJson, 'id': 'product-2', 'name': 'Jabón'},
        ];
      final repository = ProductsRepository(dataSource);
      final cubit = ReadProductCubit(repository);

      expect(cubit.state, isA<ReadProductInitial>());

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadProductLoading,
        ReadProductSuccess,
      ]);
      final success = states.last as ReadProductSuccess;
      expect(success.items.map((p) => p.id), ['product-1', 'product-2']);
      expect(success.newItems, isEmpty);
      expect(success.updatedItems, isEmpty);
      expect(success.deletedItems, isEmpty);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('search reenvía keyword, productType y onlyInventory', () async {
      final dataSource = FakeProductsDataSource()
        ..searchResult = [
          {
            ...sampleProductJson,
            'id': 'product-service',
            'productType': 'service',
          },
        ];
      final repository = ProductsRepository(dataSource);
      final cubit = ReadProductCubit(repository);

      final states = await _collectStates(
        cubit,
        () =>
            cubit.search('crema', productType: 'service', onlyInventory: false),
      );

      expect(states.map((s) => s.runtimeType), [
        ReadProductLoading,
        ReadProductSuccess,
      ]);
      expect(dataSource.lastSearchKeyword, 'crema');
      expect(dataSource.lastSearchProductType, 'service');
      expect(dataSource.lastSearchOnlyInventory, isFalse);
      final success = states.last as ReadProductSuccess;
      expect(success.items.single.productType, ProductType.service);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('getById emite Loading -> Success y Error si no existe', () async {
      final dataSource = FakeProductsDataSource();
      final repository = ProductsRepository(dataSource);
      final cubit = ReadProductCubit(repository);

      final found = await _collectStates(
        cubit,
        () => cubit.getById('product-1'),
      );
      expect(found.map((s) => s.runtimeType), [
        ReadProductLoading,
        ReadProductSuccess,
      ]);
      expect((found.last as ReadProductSuccess).items.single.id, 'product-1');

      dataSource.getByIdReturnsNull = true;
      final missing = await _collectStates(
        cubit,
        () => cubit.getById('desconocido'),
      );
      expect(missing.map((s) => s.runtimeType), [
        ReadProductLoading,
        ReadProductError,
      ]);
      final error = missing.last as ReadProductError;
      expect(error.error.code, 'PRODUCT_NOT_FOUND');
      expect(error.message, defaultErrorMessages['PRODUCT_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un BadRequestException se traduce a ApiError', () async {
      final dataSource = FakeProductsDataSource()
        ..listError = BadRequestException({
          'code': 'PRODUCTS_MODULE_DISABLED',
          'reason': 'El módulo de productos físicos está desactivado.',
        }, 400);
      final repository = ProductsRepository(dataSource);
      final cubit = ReadProductCubit(repository);

      final states = await _collectStates(cubit, cubit.getAll);

      expect(states.map((s) => s.runtimeType), [
        ReadProductLoading,
        ReadProductError,
      ]);
      final error = states.last as ReadProductError;
      expect(error.error.code, 'PRODUCTS_MODULE_DISABLED');
      expect(error.message, defaultErrorMessages['PRODUCTS_MODULE_DISABLED']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('WriteProductCubit', () {
    test(
      'create/update/adjustStock/delete resetean a Initial y actualizan cache',
      () async {
        final dataSource = FakeProductsDataSource()
          ..createResult = {
            ...sampleProductJson,
            'id': 'product-new',
            'name': 'Nuevo producto',
          }
          ..updateResult = {...sampleProductJson, 'name': 'Crema actualizada'}
          ..deleteResult = sampleProductJson;
        final repository = ProductsRepository(dataSource);
        final readCubit = ReadProductCubit(repository);
        final writeCubit = WriteProductCubit(repository);

        await readCubit.getAll();
        await _pumpEventQueue();

        final created = await _collectStates(
          writeCubit,
          () => writeCubit.create(const CreateProduct(name: 'Nuevo producto')),
        );
        expect(created.map((s) => s.runtimeType), [
          WritingProduct,
          ProductCreated,
          WriteProductInitial,
        ]);
        expect((created[1] as ProductCreated).item.id, 'product-new');
        expect(dataSource.lastCreateBody!['name'], 'Nuevo producto');
        await _pumpEventQueue();
        var readState = readCubit.state as ReadProductSuccess;
        expect(readState.newItems.map((p) => p.id), ['product-new']);

        final updated = await _collectStates(
          writeCubit,
          () => writeCubit.update(
            'product-1',
            const UpdateProduct(name: 'Crema actualizada'),
          ),
        );
        expect(updated.map((s) => s.runtimeType), [
          WritingProduct,
          ProductUpdated,
          WriteProductInitial,
        ]);
        expect(dataSource.lastUpdateBody, {'name': 'Crema actualizada'});
        await _pumpEventQueue();
        readState = readCubit.state as ReadProductSuccess;
        expect(
          readState.items.firstWhere((p) => p.id == 'product-1').name,
          'Crema actualizada',
        );
        expect(readState.updatedItems.single.id, 'product-1');

        final adjusted = await _collectStates(
          writeCubit,
          () => writeCubit.adjustStock('product-1', -3),
        );
        expect(adjusted.map((s) => s.runtimeType), [
          WritingProduct,
          ProductUpdated,
          WriteProductInitial,
        ]);
        expect(dataSource.lastAdjustId, 'product-1');
        expect(dataSource.lastAdjustDelta, -3);
        expect((adjusted[1] as ProductUpdated).item.account.quantity, 17);
        await _pumpEventQueue();
        readState = readCubit.state as ReadProductSuccess;
        expect(
          readState.items
              .firstWhere((p) => p.id == 'product-1')
              .account
              .quantity,
          17,
        );

        final deleted = await _collectStates(
          writeCubit,
          () => writeCubit.delete('product-1'),
        );
        expect(deleted.map((s) => s.runtimeType), [
          WritingProduct,
          ProductDeleted,
          WriteProductInitial,
        ]);
        await _pumpEventQueue();
        readState = readCubit.state as ReadProductSuccess;
        expect(readState.deletedItems.single.id, 'product-1');

        await readCubit.close();
        await writeCubit.close();
        repository.disposeReactiveRepo();
      },
    );

    test('update de un id inexistente emite Error', () async {
      final dataSource = FakeProductsDataSource()..updateReturnsNull = true;
      final repository = ProductsRepository(dataSource);
      final cubit = WriteProductCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.update('missing', const UpdateProduct(name: 'X')),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingProduct,
        WriteProductError,
      ]);
      final error = states.last as WriteProductError;
      expect(error.error.code, 'PRODUCT_NOT_FOUND');
      expect(error.message, defaultErrorMessages['PRODUCT_NOT_FOUND']);

      await cubit.close();
      repository.disposeReactiveRepo();
    });

    test('un code del backend expone el mensaje amigable del mapa', () async {
      final dataSource = FakeProductsDataSource()
        ..createError = BadRequestException({
          'code': 'PRODUCTS_MODULE_DISABLED',
          'reason': 'El módulo de productos físicos está desactivado.',
        }, 400);
      final repository = ProductsRepository(dataSource);
      final cubit = WriteProductCubit(repository);

      final states = await _collectStates(
        cubit,
        () => cubit.create(const CreateProduct(name: 'Producto físico')),
      );

      expect(states.map((s) => s.runtimeType), [
        WritingProduct,
        WriteProductError,
      ]);
      final error = states.last as WriteProductError;
      expect(error.error.code, 'PRODUCTS_MODULE_DISABLED');
      expect(error.message, defaultErrorMessages['PRODUCTS_MODULE_DISABLED']);
      expect(error.message, isNot(contains('PRODUCTS_MODULE_DISABLED')));

      await cubit.close();
      repository.disposeReactiveRepo();
    });
  });

  group('ProductsRepository', () {
    test('getProductsByIds parsea {count, data} y envía los ids', () async {
      final dataSource = FakeProductsDataSource()
        ..byIdsResult = [
          sampleProductJson,
          {...sampleProductJson, 'id': 'product-2'},
        ];
      final repository = ProductsRepository(dataSource);

      final products = await repository.getProductsByIds([
        'product-1',
        'product-2',
      ]);

      expect(products.map((p) => p.id), ['product-1', 'product-2']);
      expect(dataSource.lastIds, ['product-1', 'product-2']);

      repository.disposeReactiveRepo();
    });
  });
}
