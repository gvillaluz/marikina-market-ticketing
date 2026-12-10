# Marikina Market Ticketing

The system market enforcers and administrators use to record violations by market vendors and track how each ticket is settled.

## Penalties

**Penalty Type**:
How a vendor settles a ticket: Cash Fine, Blood Donation or Community Service. Every ticket has one; warnings have none.
_Avoid_: Penalty option, settlement type

**Cash Fine**:
A penalty settled by paying money. It ends as Paid.

**Blood Donation**:
A penalty settled by donating blood. It ends as Cleared.

**Community Service**:
A penalty settled by working a set number of hours. It ends as Cleared.

**Severity Level**:
The rank of the penalty the Market Code prescribes for an offence, from Level 1 (fine only, up to ₱1,000) to Level 5 (imprisonment). It comes from the Code, never from someone's judgement, and how the vendor settles does not change it. A ticket takes the highest level among its violations.
_Avoid_: Step, scoring classification, Minor/Moderate/High

**Additional Penalty**:
A penalty the Market Code explicitly prescribes for an offence besides, or instead of, a fine: confiscation, suspension or impounding; closure or revocation; or imprisonment. Only these affect the Severity Level.

**Recommended Penalty**:
A penalty the Market Code only recommends or allows ("recommendation", "possible", "may"). It is recorded but never affects the Severity Level.
_Avoid_: Additional Penalty

**Surcharge**:
An extra charge on top of a fee or fine, such as a multiple of a rate or a late percentage. It is money, not an Additional Penalty, and never affects the Severity Level.

## Ticket statuses

**Ticket Status**:
Where a ticket stands in being settled. Warnings have no status.

**Pending**:
The starting status of every ticket when it is issued. Set only by the system.

**Overdue**:
A Pending ticket left unsettled past its deadline. Set only by the system.

**In Progress**:
A Community Service ticket whose hours have started but are not finished. Only Community Service tickets can be In Progress.

**Contested**:
A ticket whose penalty is being disputed. If the contest is rejected, the system returns it to Pending or Overdue.
_Avoid_: Disputed, appealed

**Reject contest**:
The decision that a Contested ticket's dispute fails, so the penalty is owed again.

**Waived**:
A ticket the market office has cancelled without the vendor settling it.

**Paid**:
A Cash Fine ticket that has been settled. Only Cash Fine tickets can be Paid.

**Cleared**:
A Blood Donation or Community Service ticket that has been settled. Never used for Cash Fine.

## Recommended actions

**Recommended Action**:
A suggested next step for a market section where the same Violation Category appears on at least two warnings or tickets in the last 30 days. Shown to administrators from highest risk to lowest.
_Avoid_: Smart recommendation, AI suggestion

**Violation Category**:
One of the 29 violation groupings used to group related issues for Recommended Actions, carrying a fixed category weight from 1 to 3 and one standard action text. Separate from an individual Ordinance on a ticket.
_Avoid_: Topic, class label

**Finding**:
A Violation Category identified from the written description of a submitted warning or ticket. One record can have zero, one or more Findings, and ticked ordinances do not create Findings.

**Section Risk Level**:
The rank of a market section's 30-day violation pattern on a Recommended Action: Low, Moderate or High, where warnings count at half the weight of tickets. Never used for a ticket's 1–5 Market Code Severity Level.
_Avoid_: Severity Level

**Pattern Confidence**:
How strongly a market section's 30-day record count backs a Recommended Action: High (8 or more warnings and tickets in the section), Moderate (5 to 7) or Low (4 or fewer).
