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

## Update 2026-12-15: merge queue is impossible on this account (measured)

Creating a `merge_queue` ruleset on estate repos returns `422 Invalid
rule 'merge_queue'` (empty reason; a byte-identical envelope with a
`deletion` rule returns 201). Independent measurements agree on the
binding constraint: merge queue exists only for **organization-owned**
repositories (public org repos on any plan; private ones on Enterprise
Cloud). `WyattAu` is a personal account (`gh api /users/WyattAu` ->
`"type": "User"`), so no ruleset JSON, UI click, or plan change enables
it here.

What remains valid from this ADR: the `merge_group:` triggers (dormant
but required the day a queue exists), branch protection with required
checks, and the ruleset files. The pilot is **suspended, not abandoned**:
the options are (1) transfer tier-A repos to an organization, which
re-enables the exact pilot as written, or (2) stay serial and rely on
required checks + the up-to-date policy. That is an owner decision, and
this ADR does not presuppose it.
