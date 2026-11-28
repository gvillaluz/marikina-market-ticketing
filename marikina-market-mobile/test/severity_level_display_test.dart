import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:marikina_market_mobile/core/shared/domain/enums/penalty_type.dart';
import 'package:marikina_market_mobile/core/theme/app_theme.dart';
import 'package:marikina_market_mobile/features/tickets/domain/entities/fine_summary.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/inspections/widgets/preview/penalty_details_section.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/inspections/widgets/preview/submit_confirmation_bottom_sheet.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/tickets/widgets/ticket_penalty_detail.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/widgets/severity_level_badge.dart';

import 'inspection_card_layout_test.dart' show show, ticket;

Future<void> pump(WidgetTester tester, Widget child) => tester.pumpWidget(
  MaterialApp(
    theme: AppTheme.light,
    home: Scaffold(body: SingleChildScrollView(child: child)),
  ),
);

void expectNoOldSeverity() {
  for (final old in ['Minor', 'Moderate', 'High']) {
    expect(find.textContaining(old), findsNothing, reason: old);
  }
}

void main() {
  group('the level badge gets its own full-width line under its label', () {
    testWidgets('preview', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 20),
          child: PenaltyDetailsSection(
            severityLevel: 3,
            penaltyType: PenaltyType.cashFine,
            totalFineAmount: 2300,
            communityHrs: null,
          ),
        ),
      );
      expectOwnLine(tester, 'SEVERITY LEVEL:');
    });

    testWidgets('submit confirmation', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        SubmitConfirmationBottomSheet(
          onPressed: () {},
          fineSummary: FineSummary(
            totalPaymentAmount: 2300,
            severityLevel: 3,
            breakdownItems: const [],
          ),
          penaltyType: PenaltyType.cashFine,
          severityLevel: 3,
          isTicket: true,
        ),
      );
      expectOwnLine(tester, 'Severity Level');
    });

    testWidgets('ticket details', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 20),
          child: TicketPenaltyDetail(
            severityLevel: 3,
            penaltyType: PenaltyType.cashFine,
            dueDate: DateTime(2026, 11, 28),
            totalFineAmount: 2300,
          ),
        ),
      );
      expectOwnLine(tester, 'SEVERITY LEVEL:');
    });
  });

  test('the five levels use the website wording; no level shows a dash', () {
    expect(
      [
        for (final level in [1, 2, 3, 4, 5, null])
          SeverityLevelBadge.label(level),
      ],
      [
        'Level 1 · Fine up to ₱1,000',
        'Level 2 · Fine over ₱1,000',
        'Level 3 · Confiscation or suspension',
        'Level 4 · Closure or revocation',
        'Level 5 · Imprisonment',
        '—',
      ],
    );
  });

  testWidgets('the inspection card badge shows the level', (tester) async {
    await show(tester, ticket());
    expect(find.text('Level 3 · Confiscation or suspension'), findsOneWidget);
    expectNoOldSeverity();
  });

  testWidgets('the preview shows the ticket\'s level', (tester) async {
    await pump(
      tester,
      const PenaltyDetailsSection(
        severityLevel: 4,
        penaltyType: PenaltyType.cashFine,
        totalFineAmount: 1000,
        communityHrs: null,
      ),
    );
    expect(find.text('SEVERITY LEVEL:'), findsOneWidget);
    expect(find.text('Level 4 · Closure or revocation'), findsOneWidget);
    expectNoOldSeverity();
  });

  testWidgets('the submit confirmation shows the ticket\'s level', (
    tester,
  ) async {
    await pump(
      tester,
      SubmitConfirmationBottomSheet(
        onPressed: () {},
        fineSummary: FineSummary(
          totalPaymentAmount: 1000,
          severityLevel: 4,
          breakdownItems: const [],
        ),
        penaltyType: PenaltyType.cashFine,
        severityLevel: 4,
        isTicket: true,
      ),
    );
    expect(find.text('Severity Level'), findsOneWidget);
    expect(find.text('Level 4 · Closure or revocation'), findsOneWidget);
    expectNoOldSeverity();
  });

  testWidgets('ticket details show the level, or a dash when it has none', (
    tester,
  ) async {
    await pump(
      tester,
      TicketPenaltyDetail(
        severityLevel: 2,
        penaltyType: PenaltyType.cashFine,
        dueDate: DateTime(2026, 11, 28),
        totalFineAmount: 1500,
      ),
    );
    expect(find.text('Level 2 · Fine over ₱1,000'), findsOneWidget);
    await pump(
      tester,
      TicketPenaltyDetail(
        severityLevel: null,
        penaltyType: PenaltyType.cashFine,
        dueDate: DateTime(2026, 11, 28),
        totalFineAmount: 500,
      ),
    );
    expect(find.text('—'), findsOneWidget);
    expectNoOldSeverity();
  });
}

// A long wording such as "Level 3 · Confiscation or suspension" wrapped inside
// the narrow value column. On its own line it starts where the label starts and
// below it, so it gets the whole row.
void expectOwnLine(WidgetTester tester, String label) {
  final labelBox = tester.getRect(find.text(label));
  final badgeBox = tester.getRect(find.byType(SeverityLevelBadge));
  expect(badgeBox.left, labelBox.left);
  expect(badgeBox.top, greaterThanOrEqualTo(labelBox.bottom));
}

void narrowPhone(WidgetTester tester) {
  tester.view.physicalSize = const Size(360, 800);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
}
