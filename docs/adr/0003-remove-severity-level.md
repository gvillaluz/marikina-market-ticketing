---
status: accepted
---

# Remove the Severity Level: no written basis ranks one penalty above another

Supersedes [ADR 0001](0001-severity-level-from-market-code.md).

ADR 0001 gave every ticket a Severity Level from 1 to 5, built from the penalties in Ordinance 011, Series 2014. The Code prescribes each penalty, but it never ranks one penalty above another. Grouping the penalties into five levels, ordering those levels, and letting them make up 30% of every business's compliance score were the researchers' own assumption, and the team cannot defend that ranking to the thesis panel. We decided (2026-12-11, #183) to remove the Severity Level from the whole system: server, website, phone and database.

Rules:

- Each offence rule keeps its Penalty Terms text, which already states every non-money penalty the Code prescribes (closure, confiscation, imprisonment), in the Code's own words. The Additional Penalty choice is removed.
- Every ticket counts the same in a business's compliance score. The score keeps its three other parts, re-weighted: Violation Frequency 40%, Recency 30%, Penalty Payment History 30% (was 30 / 20 / severity 30 / 20). The standing bands do not change.
- All business scores switch to the new weights at once: the database change marks every score as due, and the server's existing score update recalculates them when the new version starts.
- The monthly analytics chart shows tickets and warnings per month instead of five levels.
- Section Risk Level on Recommended Actions is a separate concept and stays.

## Considered Options

- **Keep the 1–5 levels**: rejected, the ranking has no written source.
- **Hide the levels from screens but keep them in the score**: rejected, the score would still rest on the same unsupported ranking, only less visibly.

## Consequences

- A minor and a serious offence now count the same in the score. The score rests only on what the system records: how often, how recently, and whether penalties were paid.
- Offence rules with no fine set (for example "Closure", or "20 days imprisonment + license cancellation") still cannot be ticketed until no-fine ticketing is built separately. This limit, first noted in ADR 0001, is kept in the backlog.
- The database change is irreversible: the saved levels and Additional Penalties are dropped.
