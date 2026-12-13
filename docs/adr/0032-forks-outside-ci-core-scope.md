# 0032: upstream forks are outside CI-CORE scope

- **Status**: Proposed
- **Date**: 2026-12-13
- **Deciders**: Wyatt Au (pending)
- **Relates to**: CI-CORE.md scope, ADR-0030, estate.yml

## Context

The 2026-12-13 estate scan leaves 20 HIGH and most timeout/permissions
MED findings in exactly two repos: `tauri` and `cargo-semver-checks`.
Both are upstream-derived: their workflows are maintained by the
upstream project, and local edits diverge from upstream on every sync.
CI-CORE C1/C2 (kit consumption, kit pinning) already exempted forks in
prose; the audit counts did not reflect that, so the estate looked red
for reasons no one can act on.

## Decision

Forks are out of CI-CORE scope for C1/C2 (consumption, pinning) and are
reported separately, not counted into the estate HIGH/MED totals that
drive graduation. `estate.yml` is the scope of record: a repo marked as a
fork there is excluded by `ci-audit.py --exclude-forks` (or an explicit
`--repos` list). C3-C5 (least privilege, time hygiene, sprawl) still
apply to forks only where the local copy already diverges from upstream;
they are advisory there, never gating. A fork that becomes estate-owned
(upstream abandoned, local divergence intended) loses the marker and
re-enters scope.

## Consequences

- "non-fork HIGH remaining" is the number that gates; today it is 0.
- The two forks keep their findings visible in the per-repo report but
  cannot block graduation or red the kit's `ci-audit` job for unrelated
  repos.
- A future estate-owned fork needs one explicit estate.yml edit to
  re-enter scope, which is also the moment someone decides to own its CI.
