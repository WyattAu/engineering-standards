# 0051: Forgejo is the CI authority; GitHub Actions is the mirror; capacity exhaustion is a declared exception

- **Status**: Proposed
- **Date**: 2026-12-27
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: ADR-0045 (self-hosted runner scope), CI-CORE C1..C7,
  `docs/ci-cost-audit-2026-12-22.md`, SM-6

## Context

The 2026-12-22 CI cost audit found hosted-minute exhaustion: GitHub
Actions jobs in trade-tester (98/100) and skygauge (50/50) fail before
starting with "recent account payments have failed or your spending limit
needs to be increased". The operator's decision: no GitHub billing.
Meanwhile the fleet's canonical forge is Forgejo
(forgejo.wyattau.com, ssh alias `forgejo`), with self-hosted runners
(M710q build board and guests), and GitHub is the public mirror
(`~/.config/opencode/AGENTS.md`, estate devices table).

A CI that is red 100 percent of the time is not a gate: it is wallpaper
that teaches every session to ignore CI (the same lesson as
engineering-standards AGENTS rule 2).

## Decision

1. **Forgejo is the CI authority** for every repo it hosts; canonical
   gates run there against the shared `scripts/*` (CI-CORE C2, OMNI 1).
2. **GitHub Actions runs the public mirror only.** Private repos keep at
   most a minimal mirror workflow (docs/lint) and it is declared
   non-authoritative in the repo's estate.yml notes.
3. **Capacity exhaustion is a declared exception**, not a failure to
   paper over: a mirror job that cannot start for billing reasons carries
   the SM-6 exception shape (owner: Wyatt; reason: no GitHub billing by
   policy; review: 2027-03-31) where the workflow declares it.
4. A repo needing heavy GitHub-side CI routes to self-hosted runners via
   the ADR-0045 `RUNNER_LABELS` machinery rather than buying minutes.

## Consequences

- A red GitHub mirror is no estate signal; the cost audit's "always-red"
  findings resolve as capacity exceptions, not broken tests.
- CI investment concentrates on Forgejo workflows, where the runners are
  owned and the gates are canonical.
- The mirror's non-authority must stay visible (estate.yml note), or a
  green mirror will be mistaken for a green gate.

## Alternatives

- Buy GitHub minutes. Rejected by the operator: Forgejo runners are
  owned hardware, already provisioned.
- Mirror nothing to GitHub Actions. Rejected: the public mirror should
  show docs/build health to outside consumers at near-zero cost.
