import 'package:appointment_business/appointment_business.dart';
import 'package:test/test.dart';

class _TestErrorState with ErrorMessageMixin {
  _TestErrorState(this.error);

  @override
  final ApiError error;
}

void main() {
  group('ApiError.fromException', () {
    test('parsea "CODE: reason" desde detail', () {
      final error = ApiError.fromException(
        BadRequestException({
          'detail': 'APPOINTMENT_OVERLAP: Ya existe una cita en ese horario',
        }, 400),
      );

      expect(error.code, 'APPOINTMENT_OVERLAP');
      expect(error.reason, 'Ya existe una cita en ese horario');
      expect(
        error.detail,
        'APPOINTMENT_OVERLAP: Ya existe una cita en ese horario',
      );
    });

    test('prefiere code y reason explícitos del body', () {
      final error = ApiError.fromException(
        BadRequestException({
          'code': 'APPOINTMENT_OVERLAP',
          'reason': 'Horario ocupado',
          'detail': 'APPOINTMENT_OVERLAP: otro texto',
        }, 400),
      );

      expect(error.code, 'APPOINTMENT_OVERLAP');
      expect(error.reason, 'Horario ocupado');
    });

    test('usa el fallback por tipo de excepción', () {
      expect(
        ApiError.fromException(UnauthorizedException({})).code,
        'UNAUTHORIZED',
      );
      expect(ApiError.fromException(ForbiddenException({})).code, 'FORBIDDEN');
      expect(
        ApiError.fromException(NoInternetException({})).code,
        'NO_INTERNET',
      );
      expect(ApiError.fromException(ServerException({})).code, 'SERVER_ERROR');
      expect(
        ApiError.fromException(InternalRequestException({})).code,
        'INTERNAL_ERROR',
      );
      expect(
        ApiError.fromException(BadRequestException({}, 400)).code,
        'CLIENT_ERROR',
      );
    });

    test('detail en lista (422) produce CLIENT_ERROR', () {
      final error = ApiError.fromException(
        BadRequestException({
          'detail': [
            {
              'loc': ['body', 'phone'],
              'msg': 'field required',
            },
          ],
        }, 422),
      );

      expect(error.code, 'CLIENT_ERROR');
      expect(error.detail, isNull);
      expect(_TestErrorState(error).message, isNotEmpty);
    });

    test('excepción genérica produce UNKNOWN_ERROR con toString', () {
      final error = ApiError.fromException(Exception('boom'));

      expect(error.code, 'UNKNOWN_ERROR');
      expect(error.detail, contains('boom'));
    });
  });

  group('ErrorMessageMixin', () {
    test('devuelve el mensaje del mapa para APPOINTMENT_OVERLAP', () {
      final state = _TestErrorState(
        const ApiError(code: 'APPOINTMENT_OVERLAP'),
      );

      expect(state.message, defaultErrorMessages['APPOINTMENT_OVERLAP']);
      expect(state.message, isNot(contains('APPOINTMENT_OVERLAP')));
    });

    test('código desconocido cae en reason', () {
      final state = _TestErrorState(
        const ApiError(code: 'SOMETHING_NEW', reason: 'Texto del servidor'),
      );

      expect(state.message, 'Texto del servidor');
    });

    test('sin reason cae en detail', () {
      final state = _TestErrorState(
        const ApiError(code: 'SOMETHING_NEW', detail: 'Detalle crudo'),
      );

      expect(state.message, 'Detalle crudo');
    });

    test('sin nada cae en el mensaje genérico', () {
      final state = _TestErrorState(const ApiError(code: 'SOMETHING_NEW'));

      expect(state.message, 'Ocurrió un error inesperado.');
    });

    test('código conocido con reason usa el mapa, no el reason', () {
      final state = _TestErrorState(
        const ApiError(code: 'UNAUTHORIZED', reason: 'token expirado'),
      );

      expect(state.message, defaultErrorMessages['UNAUTHORIZED']);
    });
  });

  group('ApiError.fromBody', () {
    test('respeta fallbackCode', () {
      final error = ApiError.fromBody({
        'detail': 'sin formato',
      }, fallbackCode: 'HTTP_ERROR');

      expect(error.code, 'HTTP_ERROR');
      expect(error.detail, 'sin formato');
      expect(error.reason, isNull);
    });
  });
}
