import 'package:marikina_market_mobile/features/tickets/domain/entities/fine_breakdown_item.dart';
import '../enums/fine_kind.dart';

class FineSummary {
  final double? totalPaymentAmount;
  final int? severityLevel;
  final List<FineBreakdownItem> breakdownItems;
  final bool allowBloodDonation, allowCommunityService;

  FineSummary({
    required this.totalPaymentAmount,
    required this.severityLevel,
    required this.breakdownItems,
    this.allowBloodDonation = false,
    this.allowCommunityService = false,
  });

  bool get isAssessable =>
      breakdownItems.isNotEmpty &&
      breakdownItems.every(
        (item) => !item.isDuplicate && item.hasConfirmedAmount,
      );

  FineSummary withAssessments(Map<int, double> amounts) {
    final items = breakdownItems
        .map(
          (item) => item.fineKind == FineKind.upTo
              ? item.withPaymentAmount(amounts[item.ordinanceId])
              : item,
        )
        .toList();
    final complete =
        items.isNotEmpty &&
        items.every((item) => !item.isDuplicate && item.hasConfirmedAmount);
    return FineSummary(
      totalPaymentAmount: complete
          ? double.parse(
              items
                  .fold<double>(0, (total, item) => total + item.paymentAmount!)
                  .toStringAsFixed(2),
            )
          : null,
      severityLevel: severityLevel,
      breakdownItems: items,
      allowBloodDonation:
          items.isNotEmpty &&
          items.every(
            (item) =>
                item.fineKind != FineKind.unconfirmed &&
                item.offenseNumber == 1 &&
                item.allowBloodDonation,
          ),
      allowCommunityService:
          items.isNotEmpty &&
          items.every(
            (item) =>
                item.fineKind != FineKind.unconfirmed &&
                item.offenseNumber == 1 &&
                item.allowCommunityService,
          ),
    );
  }
}
