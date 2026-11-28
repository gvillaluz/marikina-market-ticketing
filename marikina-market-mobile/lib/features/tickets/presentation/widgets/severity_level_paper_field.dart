import 'package:flutter/material.dart';
import 'package:marikina_market_mobile/core/theme/app_theme.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/widgets/severity_level_badge.dart';

// The level gets its own line under its label: beside the label the longest
// wording wraps inside the badge on a phone.
class SeverityLevelPaperField extends StatelessWidget {
  final int? level;
  const SeverityLevelPaperField({required this.level, super.key});

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Text('SEVERITY LEVEL:', style: AppTheme.ticketPaperLabelStyle),
      const SizedBox(height: AppTheme.ticketTinyGap),
      SeverityLevelBadge(level: level),
    ],
  );
}
