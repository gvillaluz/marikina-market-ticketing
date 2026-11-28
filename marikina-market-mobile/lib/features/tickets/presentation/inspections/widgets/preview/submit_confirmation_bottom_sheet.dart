import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:marikina_market_mobile/core/shared/presentation/widgets/app_primary_btn.dart';
import 'package:marikina_market_mobile/core/theme/app_theme.dart';
import 'package:marikina_market_mobile/core/utils/date_formatter_util.dart';
import 'package:marikina_market_mobile/features/tickets/domain/entities/fine_summary.dart';
import 'package:marikina_market_mobile/core/shared/domain/enums/penalty_type.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/inspections/widgets/preview/inspection_confirmation_detail.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/widgets/severity_level_badge.dart';

class SubmitConfirmationBottomSheet extends StatefulWidget {
  final VoidCallback onPressed;
  final FineSummary? fineSummary;
  final PenaltyType? penaltyType;
  final int? communityServiceHrs;
  final int? severityLevel;
  final bool isTicket;
  const SubmitConfirmationBottomSheet({
    required this.onPressed,
    this.fineSummary,
    this.penaltyType,
    this.communityServiceHrs,
    this.severityLevel,
    required this.isTicket,
    super.key,
  });
  @override
  State<SubmitConfirmationBottomSheet> createState() =>
      _SubmitConfirmationBottomSheetState();
}

class _SubmitConfirmationBottomSheetState
    extends State<SubmitConfirmationBottomSheet> {
  static final _currencyFormat = NumberFormat.currency(
    locale: 'en_PH',
    symbol: '\u20b1',
  );
  bool _confirmed = false;
  void _confirm() {
    if (_confirmed) return;
    setState(() => _confirmed = true);
    widget.onPressed();
  }

  @override
  Widget build(BuildContext context) => SafeArea(
    top: false,
    child: SingleChildScrollView(
      // No top padding: the sheet's drag handle already leaves air above the title.
      padding: AppTheme.inspectionCardPadding
          .copyWith(top: 0)
          .add(
            EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
          ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppTheme.inspectionSmallGap,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: AppTheme.inspectionTinyGap,
            children: [
              Text(
                widget.isTicket
                    ? 'Confirm ticket submission'
                    : 'Confirm warning submission',
                style: AppTheme.inspectionHeadingStyle.copyWith(
                  color: Theme.of(context).colorScheme.primary,
                ),
              ),
              Text(
                'Review the details before issuing this inspection record.',
                style: AppTheme.inspectionBodyStyle,
              ),
            ],
          ),
          if (widget.isTicket &&
              widget.fineSummary != null &&
              widget.penaltyType != null) ...[
            if (widget.penaltyType == PenaltyType.cashFine)
              InspectionConfirmationDetail(
                label: 'Total fine due',
                value: widget.fineSummary!.totalPaymentAmount == null
                    ? 'Assessment unavailable'
                    : _currencyFormat.format(
                        widget.fineSummary!.totalPaymentAmount,
                      ),
              ),
            InspectionConfirmationDetail(
              label: 'Penalty type',
              value: widget.penaltyType!.label,
            ),
            if (widget.communityServiceHrs != null &&
                widget.communityServiceHrs! > 0)
              InspectionConfirmationDetail(
                label: 'Service hours',
                value: '${widget.communityServiceHrs} hrs',
              ),
            if (widget.severityLevel != null)
              // Own line: beside the label the longest wording wraps in the badge.
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: AppTheme.inspectionTinyGap,
                children: [
                  Text(
                    'Severity Level',
                    style: AppTheme.inspectionCaptionStyle.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
                  ),
                  SeverityLevelBadge(level: widget.severityLevel),
                ],
              ),
            InspectionConfirmationDetail(
              label: 'Due date',
              value:
                  '${DateTimeFormatter.getDate(DateTime.now().add(const Duration(days: 5)))}\n (5 days from issuance)',
            ),
            // Just the line: the column's own gaps already space it.
            const Divider(height: 1),
            Text(
              'This violation ticket will be issued and recorded.',
              style: AppTheme.inspectionBodyStyle,
            ),
          ],
          AppPrimaryButton(
            label: widget.isTicket
                ? widget.penaltyType == PenaltyType.cashFine
                      ? widget.fineSummary?.totalPaymentAmount == null
                            ? 'Assessment unavailable'
                            : 'Issue ticket ${_currencyFormat.format(widget.fineSummary!.totalPaymentAmount)}'
                      : 'Confirm ${widget.penaltyType?.label ?? "ticket"}'
                : 'Confirm warning',
            iconData: Icons.check_circle_outline,
            onPressed: _confirmed ? null : _confirm,
          ),
          OutlinedButton(
            onPressed: _confirmed ? null : () => Navigator.pop(context),
            child: const Text('Back'),
          ),
        ],
      ),
    ),
  );
}
