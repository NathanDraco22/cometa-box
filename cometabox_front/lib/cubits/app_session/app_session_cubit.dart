import 'package:appointment_business/appointment_business.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../config/app_client_config.dart';
import '../../src/core/app_config_manager.dart';
import 'app_session_state.dart';

class _ServinStatusHttpClient with HttpService {
  Future<ServinStatusInfo> fetchServinStatus() async {
    final uri = HttpTools.generateUri('/auths/servin-status');
    final headers = HttpTools.generateAuthHeaders();
    final json = await getQuery(uri, headers: headers);
    return ServinStatusInfo.fromJson(json);
  }
}

class AppSessionCubit extends Cubit<AppSessionState> {
  AppSessionCubit({
    required AuthRepository authRepository,
    required BranchesRepository branchesRepository,
    required AppConfigManager configManager,
    ServinRepository? servinRepository,
  }) : _authRepository = authRepository,
       _branchesRepository = branchesRepository,
       _configManager = configManager,
       _servinRepository =
           servinRepository ?? ServinRepository(ServinDataSource()),
       super(const AppSessionState());

  final AuthRepository _authRepository;
  final BranchesRepository _branchesRepository;
  final AppConfigManager _configManager;
  final ServinRepository _servinRepository;
  final _ServinStatusHttpClient _statusClient = _ServinStatusHttpClient();

  Future<void> initialize() async {
    emit(state.copyWith(status: AppSessionStatus.initial, clearError: true));

    AppointmentClient.instance.configure(AppClientConfig(_configManager));

    final nickname = _configManager.servinNickname;
    final baseUrl = _configManager.baseUrl;

    if (nickname.isEmpty) {
      emit(
        state.copyWith(
          status: AppSessionStatus.unactivated,
          baseUrl: baseUrl,
          servinNickname: '',
          clearServinStatus: true,
          clearUser: true,
        ),
      );
      return;
    }

    ServinStatusInfo? servinStatus;
    try {
      servinStatus = await _statusClient.fetchServinStatus();
    } catch (error) {
      emit(
        state.copyWith(
          status: AppSessionStatus.unactivated,
          baseUrl: baseUrl,
          servinNickname: nickname,
          clearServinStatus: true,
          clearUser: true,
          error: ApiError.fromException(error),
        ),
      );
      return;
    }

    final accessToken = _configManager.accessToken;
    final refreshToken = _configManager.refreshToken;
    final savedUser = _configManager.savedUser;

    if (accessToken == null ||
        accessToken.isEmpty ||
        refreshToken == null ||
        refreshToken.isEmpty ||
        savedUser == null) {
      emit(
        state.copyWith(
          status: AppSessionStatus.unauthenticated,
          baseUrl: baseUrl,
          servinNickname: nickname,
          servinStatus: servinStatus,
          clearUser: true,
        ),
      );
      return;
    }

    AppointmentClient.instance.setTokens(
      accessToken: accessToken,
      refreshToken: refreshToken,
    );

    try {
      await _authRepository.checkUser(accessToken);
    } catch (_) {
      try {
        final refreshed = await _authRepository.refreshToken(
          refreshToken: refreshToken,
        );
        await _configManager.setTokens(
          accessToken: refreshed.token,
          refreshToken: refreshed.refreshToken,
        );
      } catch (_) {
        await _clearLocalAuth();
        emit(
          state.copyWith(
            status: AppSessionStatus.unauthenticated,
            baseUrl: baseUrl,
            servinNickname: nickname,
            servinStatus: servinStatus,
            clearUser: true,
          ),
        );
        return;
      }
    }

    final branches = await _loadBranchesSafe();
    final branchId = _resolveInitialBranch(savedUser, branches);
    await _applyActiveBranch(branchId);

    emit(
      state.copyWith(
        status: AppSessionStatus.authenticated,
        baseUrl: baseUrl,
        servinNickname: nickname,
        servinStatus: servinStatus,
        currentUser: savedUser,
        branches: branches,
        currentBranchId: branchId,
        clearError: true,
      ),
    );
  }

  Future<bool> activateWithOtp({
    required String nickname,
    required String apiKey,
    String? originServerUrl,
  }) async {
    emit(
      state.copyWith(status: AppSessionStatus.authenticating, clearError: true),
    );

    try {
      final servin = await _servinRepository.getActiveServin(
        apiKey: apiKey,
        nickname: nickname,
        originServerUrl: originServerUrl,
      );
      if (servin.url.isEmpty) {
        throw StateError('Service Manager no devolvió la URL del Servin.');
      }
      return await activateServin(
        baseUrl: servin.url,
        nickname: servin.nickname.isNotEmpty ? servin.nickname : nickname,
      );
    } catch (error) {
      emit(
        state.copyWith(
          status: AppSessionStatus.unactivated,
          error: ApiError.fromException(error),
        ),
      );
      return false;
    }
  }

  Future<bool> activateServin({
    required String baseUrl,
    required String nickname,
  }) async {
    emit(
      state.copyWith(status: AppSessionStatus.authenticating, clearError: true),
    );

    final prevBaseUrl = _configManager.baseUrl;
    final prevNickname = _configManager.servinNickname;

    await _configManager.setBaseUrl(baseUrl);
    await _configManager.setServinNickname(nickname);
    AppointmentClient.instance.configure(AppClientConfig(_configManager));

    try {
      final servinStatus = await _statusClient.fetchServinStatus();
      emit(
        state.copyWith(
          status: AppSessionStatus.unauthenticated,
          baseUrl: _configManager.baseUrl,
          servinNickname: _configManager.servinNickname,
          servinStatus: servinStatus,
          clearUser: true,
          clearError: true,
        ),
      );
      return true;
    } catch (error) {
      await _configManager.setBaseUrl(prevBaseUrl);
      await _configManager.setServinNickname(prevNickname);
      AppointmentClient.instance.configure(AppClientConfig(_configManager));
      emit(
        state.copyWith(
          status: AppSessionStatus.unactivated,
          error: ApiError.fromException(error),
        ),
      );
      return false;
    }
  }

  Future<bool> login({
    required String username,
    required String password,
  }) async {
    emit(
      state.copyWith(status: AppSessionStatus.authenticating, clearError: true),
    );

    try {
      final response = await _authRepository.login(
        LoginAttempt(username: username.trim(), password: password),
      );
      await _configManager.setTokens(
        accessToken: response.token,
        refreshToken: response.refreshToken,
      );
      await _configManager.setSavedUser(response.user);

      final branches = await _loadBranchesSafe();
      final branchId = _resolveInitialBranch(response.user, branches);
      await _applyActiveBranch(branchId);

      emit(
        state.copyWith(
          status: AppSessionStatus.authenticated,
          currentUser: response.user,
          branches: branches,
          currentBranchId: branchId,
          clearError: true,
        ),
      );
      return true;
    } catch (error) {
      emit(
        state.copyWith(
          status: AppSessionStatus.unauthenticated,
          error: ApiError.fromException(error),
        ),
      );
      return false;
    }
  }

  Future<void> changeBranch(String branchId) async {
    await _applyActiveBranch(branchId);
    emit(state.copyWith(currentBranchId: branchId, clearError: true));
  }

  Future<void> refreshBranches() async {
    final branches = await _loadBranchesSafe();
    emit(state.copyWith(branches: branches));
  }

  Future<void> logout() async {
    await _clearLocalAuth();
    emit(
      state.copyWith(
        status: AppSessionStatus.unauthenticated,
        clearUser: true,
        branches: const [],
        clearError: true,
      ),
    );
  }

  Future<void> resetActivation() async {
    await _clearLocalAuth();
    await _configManager.clearActivation();
    AppointmentClient.instance.configure(AppClientConfig(_configManager));
    emit(
      state.copyWith(
        status: AppSessionStatus.unactivated,
        servinNickname: '',
        clearServinStatus: true,
        clearUser: true,
        branches: const [],
        currentBranchId: AppointmentClient.defaultBranchId,
        clearError: true,
      ),
    );
  }

  Future<void> _clearLocalAuth() async {
    _authRepository.logout();
    await _configManager.clearAuthSession();
  }

  Future<List<BranchInDb>> _loadBranchesSafe() async {
    try {
      return await _branchesRepository.getAllBranches();
    } catch (_) {
      return const [];
    }
  }

  String _resolveInitialBranch(UserInDb user, List<BranchInDb> branches) {
    final saved = _configManager.branchId;
    if (branches.any((b) => b.id == saved && b.isActive)) {
      return saved;
    }
    if (branches.any((b) => b.id == user.defaultBranchId && b.isActive)) {
      return user.defaultBranchId;
    }
    final firstActive = branches.where((b) => b.isActive).firstOrNull;
    if (firstActive != null) return firstActive.id;
    return AppointmentClient.defaultBranchId;
  }

  Future<void> _applyActiveBranch(String branchId) async {
    await _configManager.setBranchId(branchId);
    AppointmentClient.instance.setBranchId(branchId);
  }
}
