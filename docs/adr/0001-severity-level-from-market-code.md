---
status: superseded by ADR 0003
---

# Severity Level comes from the Market Code, not from an admin's choice

Superseded by [ADR 0003](0003-remove-severity-level.md) (2026-12-11): the Severity Level was removed because the Code gives no ranking between its penalties.

At the thesis defense the panel asked why tickets have severities and where they come from. Until now an admin picked Minor, Moderate or High for each ordinance, with no written basis. We decided (2026-11-27) that the Severity Level is the rank of the penalty Ordinance 011, Series 2014 prescribes for that offence, so the answer is always "the Market Code", ranked the way Philippine law ranks penalties (fine lighter than loss of permit, loss of permit lighter than imprisonment).

| Level | Prescribed penalty |
|---|---|
| 1 | Fine only, up to ₱1,000 (the Code's own general penalty) |
| 2 | Fine only, over ₱1,000 |
| 3 | Confiscation, suspension or impounding (goods or a service taken) |
| 4 | Closure, or permit, license or lease revocation (loses the right to sell there) |
| 5 | Imprisonment |

Rules:

- The level follows the penalty for that offence number (1st, 2nd, 3rd), so repeat offences rise only when the Code makes the penalty heavier.
- A ticket takes the highest level among its violations.
- Only explicitly prescribed penalties count. Recommended penalties ("recommendation", "possible", "may") and Surcharges are kept in the rule's penalty terms text and never raise the level.
- "Up to ₱1,000 and/or up to 6 months imprisonment" is Level 1: imprisonment there is only possible and is for a court; Level 5 is only where the Code states imprisonment as the penalty.
- How the vendor settles (Cash Fine, Community Service, Blood Donation) does not change the level: the alternatives replace the same fine for the same offence.
- The market office still makes the final decision on closures; the level reflects what the Code prescribes, not the outcome.
- In the compliance score the five levels count evenly (Level 1 = 100, Level 5 = 0 for the severity part). The score weights were left unchanged.

## Considered Options

- **Keep admin-picked Minor/Moderate/High**: rejected, it has no basis (the panel's objection).
- **Fine amount on a ₱5,000 scale** (the Local Government Code limit for city ordinance fines): rejected, it cannot rank penalties that are not money, such as closure or imprisonment.
- **Drop severity from the score** (frequency, recency and payment only, like the RFM model): rejected, a minor and a serious offence would count the same.
- **Rank "and/or imprisonment" as Level 5**: rejected, 14 basic ordinances would sit at the top level and the ranking would stop telling violations apart.

## Consequences

- Rules whose only penalty has no fine (for example "Closure", or "20 days imprisonment + license cancellation") have a level, but they cannot be ticketed until no-fine ticketing is built separately, so Level 5 is not reachable by any ticket yet.
- Existing tickets are recalculated by a reviewed correction script, so business scores change on the next daily update.
