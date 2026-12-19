import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:marikina_market_mobile/core/shared/domain/enums/penalty_type.dart';
import 'package:marikina_market_mobile/core/theme/app_theme.dart';
import 'package:marikina_market_mobile/features/tickets/domain/entities/fine_summary.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/inspections/widgets/preview/penalty_details_section.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/inspections/widgets/preview/submit_confirmation_bottom_sheet.dart';
import 'package:marikina_market_mobile/features/tickets/presentation/tickets/widgets/ticket_penalty_detail.dart';

import 'inspection_card_layout_test.dart' show show, ticket;

Future<void> pump(WidgetTester tester, Widget child) => tester.pumpWidget(
  MaterialApp(
    theme: AppTheme.light,
    home: Scaffold(body: SingleChildScrollView(child: child)),
  ),
);

void expectNoLevel() {
  expect(
    find.textContaining(RegExp(r'\blevel\b', caseSensitive: false)),
    findsNothing,
  );
}

void expectPaperSpacing(WidgetTester tester) {
  final heading = tester.getRect(find.text('PENALTY DETAILS'));
  final type = tester.getRect(find.text('PENALTY TYPE:'));
  expect(type.top - heading.bottom, closeTo(AppTheme.ticketSmallGap, 2));
}

void main() {
  testWidgets('inspection card omits the level badge', (tester) async {
    await show(tester, ticket());
    expectNoLevel();
  });

  group('cash fine on a narrow phone', () {
    testWidgets('preview', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 20),
          child: PenaltyDetailsSection(
            penaltyType: PenaltyType.cashFine,
            totalFineAmount: 2300,
            communityHrs: null,
          ),
        ),
      );
      expectPaperSpacing(tester);
      expectNoLevel();
      expect(find.textContaining('2,300'), findsWidgets);
    });

    testWidgets('submit confirmation', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        SubmitConfirmationBottomSheet(
          onPressed: () {},
          fineSummary: FineSummary(
            totalPaymentAmount: 2300,
            breakdownItems: const [],
          ),
          penaltyType: PenaltyType.cashFine,
          isTicket: true,
        ),
      );
      expectNoLevel();
      expect(find.textContaining('2,300'), findsWidgets);
    });

    testWidgets('ticket details', (tester) async {
      narrowPhone(tester);
      await pump(
        tester,
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 20),
          child: TicketPenaltyDetail(
            penaltyType: PenaltyType.cashFine,
            dueDate: DateTime(2026, 11, 28),
            totalFineAmount: 2300,
          ),
        ),
      );
      expectPaperSpacing(tester);
      expectNoLevel();
      expect(find.textContaining('2,300'), findsWidgets);
    });
  });
}

void narrowPhone(WidgetTester tester) {
  tester.view.physicalSize = const Size(360, 800);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
}
