import 'package:flutter_test/flutter_test.dart';
import 'package:hive/hive.dart';
import 'package:hive/src/binary/binary_reader_impl.dart';
import 'package:hive/src/binary/binary_writer_impl.dart';
import 'package:marikina_market_mobile/features/tickets/data/models/fine_summary_model.dart';
import 'package:marikina_market_mobile/features/tickets/data/models/inspection_summary_model.dart';
import 'package:marikina_market_mobile/features/tickets/data/models/ordinance_hive_model.dart';
import 'package:marikina_market_mobile/features/tickets/data/models/ordinance_model.dart';
import 'package:marikina_market_mobile/features/tickets/data/models/ticket_detail_model.dart';

import '../../../../inspection_list_ui_test.dart' show inspectionResponse;
import '../../presentation/community_service_submission_test.dart'
    show detailResponse;

const ordinanceResponse = <String, Object?>{
  'id': 30,
  'ordinance_no': '011',
  'series': '2014',
  'section': '30',
  'title': 'Selling outside the assigned stall',
  'category': 'Licensing',
  'created_at': '2026-10-07T08:00:00Z',
  'updated_at': '2026-10-07T08:00:00Z',
  'is_active': true,
  'warning_eligible': false,
  'penalty_tier_count': 2,
  'penalty_tiers': [
    {'id': 1, 'offense_number': 1, 'fine_kind': 'Fixed', 'penalty_amount': 500},
    {
      'id': 3,
      'offense_number': 3,
      'fine_kind': 'Fixed',
      'penalty_amount': 1000,
      'penalty_terms': 'Cancellation of license',
    },
  ],
};

void main() {
  test('offline ordinance preserves offence numbers, fines and terms', () {
    final adapter = OrdinanceHiveModelAdapter();
    final writer = BinaryWriterImpl(Hive);
    adapter.write(
      writer,
      OrdinanceHiveModel.fromModel(OrdinanceModel.fromJson(ordinanceResponse)),
    );
    final tiers = adapter
        .read(BinaryReaderImpl(writer.toBytes(), Hive))
        .toEntity()
        .penaltyTiers;
    expect(tiers.map((tier) => tier.offenseNumber), [1, 3]);
    expect(tiers.map((tier) => tier.penaltyAmount), [500, 1000]);
    expect(tiers.last.penaltyTerms, 'Cancellation of license');
  });
  test('the fine summary carries both fines into the total', () {
    Map<String, Object?> line(int id) => {
      'ordinance_id': id,
      'ordinance_no': '011',
      'section': '$id',
      'payment_amount': 500,
      'offense_number': 1,
      'is_duplicate': false,
      'fine_kind': 'Fixed',
    };
    final summary = FineSummaryModel.fromJson({
      'total_payment_amount': 1000,
      'breakdown': [line(12), line(30)],
    }).toEntity();
    expect(summary.breakdownItems.map((item) => item.paymentAmount), [
      500,
      500,
    ]);
    expect(summary.totalPaymentAmount, 1000);
  });

  test('inspection and ticket replies retain identification and fine', () {
    final inspection = InspectionSummaryModel.fromJson(
      inspectionResponse,
    ).toEntity();
    expect(inspection.controlNumber, 'TKT-2026-0042');
    final ticket = TicketDetailModel.fromJson(detailResponse).toEntity();
    expect(ticket.totalFineAmount, 500);
  });
}
