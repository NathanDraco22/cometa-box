import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Paleta limpia y moderna para CometaBox.
class ColorPalette {
  ColorPalette._();

  static const Color surface = Color(0xFFF7F9FC);
  static const Color surfaceContainerLowest = Color(0xFFFFFFFF);
  static const Color surfaceContainerLow = Color(0xFFF1F4FA);
  static const Color surfaceContainer = Color(0xFFEBEEF5);
  static const Color surfaceContainerHigh = Color(0xFFE4E8F0);
  static const Color onSurface = Color(0xFF171C26);
  static const Color onSurfaceVariant = Color(0xFF475467);
  static const Color outline = Color(0xFF98A2B3);
  static const Color outlineVariant = Color(0xFFD0D5DD);

  static const Color primary = Color(0xFF005EB8);
  static const Color onPrimary = Color(0xFFFFFFFF);
  static const Color primaryContainer = Color(0xFFD6E8FF);
  static const Color onPrimaryContainer = Color(0xFF001D3D);

  static const Color secondary = Color(0xFF475467);
  static const Color secondaryContainer = Color(0xFFE4EAF4);
  static const Color onSecondaryContainer = Color(0xFF1D2939);

  static const Color error = Color(0xFFB42318);
  static const Color errorContainer = Color(0xFFFEE4E2);
  static const Color onErrorContainer = Color(0xFF7A271A);

  static const Color success = Color(0xFF067647);
  static const Color successContainer = Color(0xFFD1FADF);

  static const Color warning = Color(0xFFB54708);
  static const Color warningContainer = Color(0xFFFEF0C7);

  static const Color deepNavy = Color(0xFF0B1E36);
}

class AppTheme {
  AppTheme._();

  static ThemeData get lightTheme {
    final baseTextTheme = GoogleFonts.interTextTheme();
    final colorScheme = ColorScheme.fromSeed(
      seedColor: ColorPalette.primary,
      brightness: Brightness.light,
      surface: ColorPalette.surface,
      primary: ColorPalette.primary,
      onPrimary: ColorPalette.onPrimary,
      primaryContainer: ColorPalette.primaryContainer,
      onPrimaryContainer: ColorPalette.onPrimaryContainer,
      secondary: ColorPalette.secondary,
      secondaryContainer: ColorPalette.secondaryContainer,
      onSecondaryContainer: ColorPalette.onSecondaryContainer,
      error: ColorPalette.error,
      errorContainer: ColorPalette.errorContainer,
      onErrorContainer: ColorPalette.onErrorContainer,
    ).copyWith(
      surfaceContainerLowest: ColorPalette.surfaceContainerLowest,
      surfaceContainerLow: ColorPalette.surfaceContainerLow,
      surfaceContainer: ColorPalette.surfaceContainer,
      surfaceContainerHigh: ColorPalette.surfaceContainerHigh,
      onSurface: ColorPalette.onSurface,
      onSurfaceVariant: ColorPalette.onSurfaceVariant,
      outline: ColorPalette.outline,
      outlineVariant: ColorPalette.outlineVariant,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: ColorPalette.surface,
      textTheme: baseTextTheme.apply(
        bodyColor: ColorPalette.onSurface,
        displayColor: ColorPalette.onSurface,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: ColorPalette.surfaceContainerLowest,
        foregroundColor: ColorPalette.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: ColorPalette.surfaceContainerLowest,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: const BorderSide(color: ColorPalette.outlineVariant),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: ColorPalette.surfaceContainerLowest,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 14,
          vertical: 12,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: ColorPalette.outlineVariant),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: ColorPalette.outlineVariant),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: ColorPalette.primary, width: 1.5),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(10),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(10),
          ),
          side: const BorderSide(color: ColorPalette.outlineVariant),
        ),
      ),
      dividerTheme: const DividerThemeData(
        color: ColorPalette.outlineVariant,
        thickness: 1,
        space: 1,
      ),
    );
  }
}
