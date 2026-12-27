# Update operations standard (UO-1..UO-6)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: `STANDARDS-INDEX.md` measured 620 open
> update PRs (2026-11-09, the estate's largest unclaimed operational debt);
> DEPENDENCY-COOLDOWN (CD-1..3) and OMNI-CORE 11d own the adoption cooldown.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: operations contract; the weekly sweep is the measurement (UO-6).` |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| UO-1 | Dependabot groups by ecosystem (lang + actions, Monday), one grouped PR per ecosystem per repo (OMNI-CORE 8). | GATE (config check) | 620 singles are unreviewable noise |
| UO-2 | Minor and patch grouped PRs auto-merge when: required checks green, cooldown passed (11d), no conflicts. | GATE (branch rules) | the whole point of grouping is fewer clicks |
| UO-3 | Major bumps and security PRs bypass auto-merge; majors additionally respect the 11d cooldown and get a human reviewer. | REVIEW | majors move behavior; security urgency differs |
| UO-4 | A grouped PR older than 30 days is closed with a `rebase-me` comment and reopens on the next Monday run; stale-PR closure never deletes the branch lock. | GATE (weekly sweep) | stale PRs rot the dependency picture |
| UO-5 | An auto-merged change that breaks a consumer within 48h is reverted first, diagnosed second; the revert is not a failure. | REVIEW | bisectability beats heroics |
| UO-6 | Weekly MEASURE: open dependabot PRs older than 30 days, per repo, recorded in the repo's loop log; the estate target is zero. | MEASURE (weekly) | the number is the gate until a workflow enforces it |

## Adopting

The estate.yml `updates:` block (planned) declares per-repo grouping and
auto-merge policy; until it exists, UO-6 runs by hand each Monday loop.
