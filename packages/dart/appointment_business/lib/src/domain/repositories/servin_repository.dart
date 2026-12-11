import '../../data/servin_data_source.dart';
import '../models/servin/public_servin_model.dart';

class ServinRepository {
  final ServinDataSource servinDataSource;

  ServinRepository(this.servinDataSource);

  Future<PublicServinModel> getActiveServin({
    required String apiKey,
    required String nickname,
    String? originServerUrl,
  }) async {
    final res = await servinDataSource.getActiveServin(
      apiKey: apiKey,
      nickname: nickname,
      originServerUrl: originServerUrl,
    );
    return PublicServinModel.fromJson(res);
  }

  Future<PublicServinModel> getCurrentDemoServin({
    String? originServerUrl,
  }) async {
    final res = await servinDataSource.getCurrentDemoServin(
      originServerUrl: originServerUrl,
    );
    return PublicServinModel.fromJson(res);
  }

  Future<Map<String, dynamic>> getServinStatus() {
    return servinDataSource.getServinStatus();
  }
}
