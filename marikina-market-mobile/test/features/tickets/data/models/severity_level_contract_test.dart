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

// Section 30 of the Market Code: 1st offence ₱500 fine (Level 1),
// 3rd offence ₱1,000 fine plus license cancellation (Level 4).
// No old `severity` field: the app must work once #170 removes it.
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
    {
      'id': 1,
      'offense_number': 1,
      'fine_kind': 'Fixed',
      'penalty_amount': 500,
      'additional_penalty': 'None',
      'severity_level': 1,
    },
    {
      'id': 3,
      'offense_number': 3,
      'fine_kind': 'Fixed',
      'penalty_amount': 1000,
      'additional_penalty': 'ClosureRevocation',
      'severity_level': 4,
    },
  ],
};

void main() {
  test('each offence rule of an ordinance carries its Severity Level', () {
    final tiers = OrdinanceModel.fromJson(
      ordinanceResponse,
    ).toEntity().penaltyTiers;
    expect(tiers.map((tier) => tier.severityLevel), [1, 4]);
  });

  test('the offline copy keeps each offence rule\'s Severity Level', () {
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
    expect(tiers.map((tier) => tier.severityLevel), [1, 4]);
  });

  test('the fine summary carries each violation\'s level and the highest', () {
    Map<String, Object?> line(int id, int level) => {
      'ordinance_id': id,
      'ordinance_no': '011',
      'section': '$id',
      'payment_amount': 500,
      'severity_level': level,
      'offense_number': 1,
      'is_duplicate': false,
      'fine_kind': 'Fixed',
    };
    final summary = FineSummaryModel.fromJson({
      'total_payment_amount': 1000,
      'severity_level': 4,
      'breakdown': [line(12, 1), line(30, 4)],
    }).toEntity();
    expect(summary.severityLevel, 4);
    expect(summary.breakdownItems.map((item) => item.severityLevel), [1, 4]);
    // An "up to" fine ranks by its maximum, so assessing it keeps the level.
    expect(summary.withAssessments({}).severityLevel, 4);
  });

  test('inspection list entries and ticket details carry the level', () {
    final summary = InspectionSummaryModel.fromJson({
      ...inspectionResponse,
      'severity': null,
      'severity_level': 3,
    }).toEntity();
    expect(summary.severityLevel, 3);
    final ticket = TicketDetailModel.fromJson({
      ...detailResponse,
      'severity': null,
      'severity_level': 2,
    }).toEntity();
    expect(ticket.severityLevel, 2);
  });
}
