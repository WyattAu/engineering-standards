# 0054: evidence before drafting; zero-adoption retirement sweep (SM-14)

- **Status**: Proposed
- **Date**: 2026-12-27
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: STANDARDS-MODEL (SM-14), STANDARDS-CORE §9 (decline),
  PATTERN-CORE R6, EP-3, standards-audit 2026-12-27

## Context

The index grew from 68 to 77 concerns in six weeks. Nothing in the corpus
prevents drafting a standard before evidence exists, and nothing retires a
standard whose adoption stays zero forever. STANDARDS-CORE §9 declines
domains without evidence, but the inverse gate (evidence required to
draft) is implicit, and retirement has no trigger.

## Decision

Add SM-14 to STANDARDS-MODEL:

1. **Evidence before drafting.** A concern enters `STANDARDS-INDEX.md` at
   `declared` only with its grounding named (STANDARDS-CORE §4.6): either
   a measured failure mode with a date and command, or two real consumers.
   A concern that cannot name its grounding is a tombstone (§9), not a
   draft.
2. **Zero-adoption retirement sweep.** Each quarterly audit sweep lists
   every row whose adoption has stayed at zero since the previous sweep
   and whose enforcement is `declared`; each such row is either adopted
   (pilot landed), gated, or retired by ADR tombstone. Rows younger than
   two sweeps are exempt.

First sweep result (2026-12-27, measured): performance budgets, fuzzing,
visual regression, update operations, incident response, privacy and data
retention (all `none`, 0 adoption: they get drafted or tombstoned this
cycle), and ASYNC, ARENA, HUGEPAGES, PROFILING (declared, 0 adoption: one
pilot each or tombstone at the next sweep). FORMAT, CONSTRAINTS, DELIVERY,
API, ENDPOINTS, ABI are exempt until the 2027-06 sweep.

## Consequences

- The index stops growing without evidence; gaps stay named but bounded.
- Declared-only standards either earn a consumer or die on a schedule.
- The sweep reuses the existing quarterly audit cadence; no new tooling.

## Alternatives

- Cap the index size numerically. Rejected: arbitrary; evidence, not
  counts, is the estate's discipline.
- Auto-retire by script. Rejected: EP-8 shape, the lint proposes and the
  operator extracts; retirement is a decision, not a cron.
