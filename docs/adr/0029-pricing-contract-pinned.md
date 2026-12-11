# ADR-0029: pricing contract pinned: Annual charges full list, Monthly truncates

- **Date**: 2026-12-11

Status: accepted 2026-12-11 · Origin: D1 discovery (money audit, 2026-12-04) · Owner: deferred a
pricing change 2026-12-09; this ADR records the pin so the next agent does not "fix" it by accident.

## Context

The subscription pricing code (clawdius billing) implements proration with integer arithmetic:

- Monthly: `12 * floor(p / 12)` truncates, e.g. 2900 -> 2892 cents.
- Annual: the "2 months free" discount cancels algebraically (`x * 10 == 12 * floor(10x/12)` only
  at exact multiples), so Annual charges the FULL list price.

Both behaviors are pinned by tests (clawdius `6ad724c`). They are surprising but they are the
PUBLISHED price behavior: changing them changes what customers are charged.

## Decision

Keep the pinned behavior unchanged. Any change to it requires a new ADR with customer-visible
impact analysis (who is charged how much more or less) and an owner decision, never a silent
refactor. The pinning tests are the contract and must not be weakened.

## Consequences

- Agents encountering the truncation or the cancelled discount must treat it as intentional.
- A future pricing change supersedes this ADR (the original text stays visible per the
  supersession rule).
- The money-path rule applies unchanged: fixed-point or checked arithmetic, no silent overflow,
  no silent behavior change.
