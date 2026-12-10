import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'exceptions/http_exceptions.dart';

/// Mixin con las operaciones HTTP base usadas por los `DataSource`.
///
/// Los cuerpos vacíos (204, 205 o sin contenido) se normalizan a `{}` y los
/// JSON que no son objetos se envuelven en `{'data': valor}` para que los
/// repositorios nunca fallen por un cast.
mixin HttpService {
  Future<Map<String, dynamic>> getQuery(
    Uri url, {
    Map<String, String>? headers,
  }) async {
    late http.Response response;

    try {
      response = await http.get(url, headers: headers);
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Future<Map<String, dynamic>> postQuery(
    Uri url,
    Map<String, dynamic> body, {
    Map<String, String>? headers,
  }) async {
    final applicationHeaders = _mergeHeaders(headers);

    late http.Response response;

    try {
      response = await http.post(
        url,
        body: jsonEncode(body),
        headers: applicationHeaders,
      );
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Future<Map<String, dynamic>> putQuery(
    Uri url,
    Map<String, dynamic> body, {
    Map<String, String>? headers,
  }) async {
    final applicationHeaders = _mergeHeaders(headers);

    late http.Response response;

    try {
      response = await http.put(
        url,
        body: jsonEncode(body),
        headers: applicationHeaders,
      );
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Future<Map<String, dynamic>> patchQuery(
    Uri url, {
    Map<String, dynamic>? body,
    Map<String, String>? headers,
  }) async {
    final applicationHeaders = _mergeHeaders(headers);

    late http.Response response;

    try {
      response = await http.patch(
        url,
        body: body == null ? null : jsonEncode(body),
        headers: applicationHeaders,
      );
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Future<Map<String, dynamic>> deleteQuery(
    Uri url, {
    Map<String, String>? headers,
  }) async {
    late http.Response response;

    try {
      response = await http.delete(url, headers: headers);
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Future<Map<String, dynamic>> multipartQuery(
    Uri url,
    Uint8List bytes, {
    String fileName = '',
    String mediaType = 'image/jpeg',
    Map<String, String>? headers,
  }) async {
    final request = http.MultipartRequest('POST', url);

    if (headers != null) {
      request.headers.addAll(headers);
    }

    request.files.add(
      http.MultipartFile.fromBytes(
        'file',
        bytes,
        filename: fileName,
        contentType: http.MediaType.parse(mediaType),
      ),
    );

    late http.Response response;

    try {
      final streamedRequest = await request.send();
      response = await http.Response.fromStream(streamedRequest);
    } catch (error) {
      throw NoInternetException({'message': error.toString()});
    }

    return _processResponse(response);
  }

  Map<String, String> _mergeHeaders(Map<String, String>? headers) {
    final contentType = {'Content-Type': 'application/json'};
    return {...contentType, ...?headers};
  }

  Map<String, dynamic> _processResponse(http.Response response) {
    final body = _decodeBody(response);

    _processStatusCode(response.statusCode, body);

    return body;
  }

  Map<String, dynamic> _decodeBody(http.Response response) {
    final rawBody = utf8.decode(response.bodyBytes);
    if (rawBody.trim().isEmpty) return <String, dynamic>{};

    final dynamic decoded;
    try {
      decoded = jsonDecode(rawBody);
    } on FormatException {
      return {'data': rawBody};
    }

    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) {
      return decoded.map((key, value) => MapEntry(key.toString(), value));
    }

    return <String, dynamic>{'data': decoded};
  }

  void _processStatusCode(int statusCode, Map<String, dynamic> body) {
    if (statusCode >= 500) {
      throw ServerException(body);
    }

    if (statusCode == 401) {
      throw UnauthorizedException(body);
    }

    if (statusCode == 403) {
      throw ForbiddenException(body);
    }

    if (statusCode >= 400) {
      throw BadRequestException(body, statusCode);
    }
  }
}
