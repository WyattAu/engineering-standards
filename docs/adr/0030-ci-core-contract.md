# 0030: CI-CORE contract, kit release channel, and CI-of-CI

- **Status**: Proposed
- **Date**: 2026-12-12
- **Deciders**: Wyatt Au (pending)
- **Relates to**: OMNI-CORE.md invariant 10 (security defaults), CI-CORE.md,
  ADR-0023 (Forgejo standby), `scripts/check-pin-consistency.py` (Loop 26),
  `scripts/audit-repo-settings.py`, LOOP.md graduation doctrine

## Context

The 2026-12-12 estate CI audit (345 repos, 1,437 first-party workflow
files, four parallel audit passes) measured the shared kit workflows as
the estate's gold standard where they are consumed (accessctl,
alloc-kit, crawlkit run at zero measurable waste) while the estate as a
whole carries 339 dirty repos: 590 HIGH findings (396 workflows on the
default write-all GITHUB_TOKEN, 116 kit callers on mutable `@main`, 78
files interpolating `${{ secrets.* }}` inside `run:`) and 1,819 MED
(1,708 jobs without `timeout-minutes`, 63 Cargo repos fully inline, 48
zero-cache cargo workflows, est. 800-1,200 paid minutes/day).

Root causes, in order:

1. The kits have no release channel: engineering-standards tags nothing,
   so callers must choose between mutable `@main` and drifting stale
   SHAs (79 pins converged once by Loop 26, then drifted again).
2. The org default workflow permission is unset, so write-all is the
   estate default and 396 files inherit it.
3. No gate reads workflow files: pinning, permissions, timeouts, and
   cache coverage are invisible to CI (zizmor covers injection on the 6
   shared workflows only).
4. Repos created before the Omni templates never migrated; 50 carry
   inline copies of kit jobs, one (aileron-gate1) a verbatim fork.

## Decision

Adopt CI-CORE.md (C1-C7) as the estate CI/CD contract:

1. **Consumption (C1)**: kit reusable workflows are the standard gates;
   inline duplication is review-blocking. Push-triggered fan-out beyond
   one caller file is review-blocking.
2. **Release channel (C2)**: engineering-standards tags kit contracts
   `kit-v<major>`; callers pin tags, never `@main`. Dependabot proposes
   the SHA behind each tag. This gives Loop 26's one-pin-per-action gate
   a stable target instead of a moving branch.
3. **Least privilege (C3)**: org default `default_workflow_permissions:
   read`; every workflow declares `permissions:`; secrets only via
   `env:` indirection.
4. **Time hygiene (C4)**: `timeout-minutes` on every job, cache on
   every compiled-language job, `cancel-in-progress` on push/PR.
5. **Modularity (C5)**: build variants through one reusable workflow;
   same-time scheduled pairs merge or stagger; `.disabled` suffix is the
   soft-off form.
6. **Meta (C6)**: engineering-standards itself consumes its own patterns.
7. **Enforcement (C7)**: `scripts/ci-audit.py` (self-tested, offline,
   8.3 s full-estate) wired advisory into `rust-kit.yml` as the
   `ci-audit` job scanning the caller's workflow files; graduates to
   gating per LOOP.md after one loop.

The org-level flip (C3) is an operator action outside git; the
per-repo `permissions:` rule stays mandatory because the org default is
invisible in review and lost on repo transfer.

## Consequences

- The 116 `@main` callers must re-pin to `kit-v1` when the first tag
  lands; until then the advisory `ci-kit-pin` finding names them. After
  graduation this is blocking, which is the point.
- The advisory `ci-audit` job adds one fast (~10 s) job to every
  rust-kit consumer; findings surface per-PR without blocking while the
  estate burns down the 339 dirty repos.
- The omni templates gain the C3 `permissions:` skeleton and a Dependabot
  grouped `github-actions` config, so new repos are born compliant.
- Pre-template repos migrate mechanically (kit caller + delete inline
  blocks); the skill layer wraps `ci-audit.py` for per-repo audit and
  migration guidance.
- Rejected option, fleet-wide remediation without a contract: no shared
  gate to keep it from re-drifting (this is exactly how the Loop 26
  convergence eroded). Rejected option, gating on day one: a gate that
  red-lights 339 repos on arrival teaches people to ignore it; advisory
  first is the house doctrine (audit-repo-settings.py precedent).
