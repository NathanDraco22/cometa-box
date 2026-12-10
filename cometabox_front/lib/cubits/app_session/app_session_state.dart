import 'package:appointment_business/appointment_business.dart';
import 'package:equatable/equatable.dart';

enum AppSessionStatus {
  initial,
  authenticating,
  unactivated,
  unauthenticated,
  authenticated,
}

class ServinStatusInfo extends Equatable {
  const ServinStatusInfo({
    required this.nickname,
    required this.isActive,
    required this.isMultiBranch,
    required this.isUsingExpirationDate,
  });

  final String nickname;
  final bool isActive;
  final bool isMultiBranch;
  final bool isUsingExpirationDate;

  factory ServinStatusInfo.fromJson(Map<String, dynamic> json) {
    return ServinStatusInfo(
      nickname: json['nickname'] as String? ?? '',
      isActive: json['isActive'] as bool? ?? true,
      isMultiBranch: json['isMultiBranch'] as bool? ?? false,
      isUsingExpirationDate: json['isUsingExpirationDate'] as bool? ?? false,
    );
  }

  @override
  List<Object?> get props => [
    nickname,
    isActive,
    isMultiBranch,
    isUsingExpirationDate,
  ];
}

class AppSessionState extends Equatable {
  const AppSessionState({
    this.status = AppSessionStatus.initial,
    this.baseUrl = AppointmentClient.defaultBaseUrl,
    this.servinNickname = '',
    this.servinStatus,
    this.currentUser,
    this.branches = const [],
    this.currentBranchId = AppointmentClient.defaultBranchId,
    this.error,
  });

  final AppSessionStatus status;
  final String baseUrl;
  final String servinNickname;
  final ServinStatusInfo? servinStatus;
  final UserInDb? currentUser;
  final List<BranchInDb> branches;
  final String currentBranchId;
  final ApiError? error;

  bool get isAuthenticated =>
      status == AppSessionStatus.authenticated && currentUser != null;

  bool get isAdmin => currentUser?.role == UserRole.admin;

  bool get hasMultipleBranches => branches.where((b) => b.isActive).length > 1;

  BranchInDb? get currentBranch {
    for (final b in branches) {
      if (b.id == currentBranchId) return b;
    }
    return branches.isNotEmpty ? branches.first : null;
  }

  String? get errorMessage {
    final err = error;
    if (err == null) return null;
    return defaultErrorMessages[err.code] ?? err.reason ?? err.detail;
  }

  AppSessionState copyWith({
    AppSessionStatus? status,
    String? baseUrl,
    String? servinNickname,
    ServinStatusInfo? servinStatus,
    bool clearServinStatus = false,
    UserInDb? currentUser,
    bool clearUser = false,
    List<BranchInDb>? branches,
    String? currentBranchId,
    ApiError? error,
    bool clearError = false,
  }) {
    return AppSessionState(
      status: status ?? this.status,
      baseUrl: baseUrl ?? this.baseUrl,
      servinNickname: servinNickname ?? this.servinNickname,
      servinStatus: clearServinStatus
          ? null
          : (servinStatus ?? this.servinStatus),
      currentUser: clearUser ? null : (currentUser ?? this.currentUser),
      branches: branches ?? this.branches,
      currentBranchId: currentBranchId ?? this.currentBranchId,
      error: clearError ? null : (error ?? this.error),
    );
  }

  @override
  List<Object?> get props => [
    status,
    baseUrl,
    servinNickname,
    servinStatus,
    currentUser,
    branches,
    currentBranchId,
    error,
  ];
}
