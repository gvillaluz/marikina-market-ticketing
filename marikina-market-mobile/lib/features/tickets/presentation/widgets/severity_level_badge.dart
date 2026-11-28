import 'package:flutter/material.dart';
import 'package:marikina_market_mobile/core/theme/app_theme.dart';

class SeverityLevelBadge extends StatelessWidget {
  final int? level;
  const SeverityLevelBadge({required this.level, super.key});

  // Same short names as the website (ADR 0001).
  static const _names = [
    'Fine up to ₱1,000',
    'Fine over ₱1,000',
    'Confiscation or suspension',
    'Closure or revocation',
    'Imprisonment',
  ];

  static String label(int? level) => level == null || level < 1 || level > 5
      ? '—'
      : 'Level $level · ${_names[level - 1]}';

  @override
  Widget build(BuildContext context) {
    final text = label(level);
    if (text == '—') return Text(text, style: AppTheme.inspectionCaptionStyle);
    return DecoratedBox(
      decoration: BoxDecoration(
        color: AppTheme.severityLevelBackground(level!),
        borderRadius: AppTheme.controlRadius,
      ),
      child: Padding(
        padding: AppTheme.inspectionBadgePadding,
        child: Text(
          text,
          style: AppTheme.inspectionCaptionStyle.copyWith(
            color: AppTheme.severityLevelColor(level!),
          ),
        ),
      ),
    );
  }
}
