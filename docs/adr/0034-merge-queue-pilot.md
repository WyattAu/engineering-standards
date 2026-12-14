# 0034: merge queue is a pilot on tier-A repos, not an estate-wide switch

- **Status**: Proposed
- **Date**: 2026-12-14
- **Deciders**: Wyatt Au (pending)
- **Relates to**: OMNI-CORE.md invariant 11g (trunk discipline), ADR-0030

## Context

The 2026-12-12 CI audit measured 0 of 125 sampled checkouts reacting to
`merge_group`, so no estate repo uses a merge queue: two PRs that are
green apart can land red together, and a red main blocks every other
merge. After CI-CORE the per-PR gate is solid, which makes the queue the
next correctness lever rather than a nice-to-have. It is also the most
disruptive workflow change we could make (merges stop being pushes),
and REST support for reading it is partial (audit-repo-settings.py must
report `unknown`, never a pass).

## Decision

Pilot the merge queue on tier-A repositories only (the ones whose CI
runtime is bounded and whose merges are frequent), starting with the
engineering-standards kit consumers. A pilot repo's `ci.yml` must handle
`merge_group` events (`on: merge_group`) or the queue entry will not run
its checks. Roll-out is one repo at a time with a measured before/after
(main-redays per week), not a fleet switch. Tier-B/C repos keep direct
pushes to main until the pilot's numbers justify expansion.

## Consequences

- Tier-A callers add `merge_group:` to their triggers; the kit needs no
  change (it is event-agnostic).
- `audit-repo-settings.py` keeps reporting merge_queue as `unknown`; the
  pilot ledger (repo, date enabled, main-redays before/after) is the
  evidence of record.
- Rejected: estate-wide switch now. With 96 repos at one workflow and
  many at three, a queue without per-repo check tuning would serialize
  merges behind the slowest job and teach people to bypass it.
