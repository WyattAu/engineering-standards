# 0035: Forgejo is the estate CI origin; GitHub is a read-only mirror

- **Status**: Accepted (2026-12-15)
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au
- **Relates to**: ADR-0023 (Forgejo standby, verification met 2026-12-15), ADR-0020 (dependency cooldown), ADR-0031 (kit release cadence), ADR-0032 (forks outside CI-CORE scope), CI-CORE.md, ROADMAP.md M-4

## Context

GitHub Actions billing was refused (2026-12-15: failed payments /
spending limit), which red-flags every GitHub-side run. The same day,
ADR-0023's acceptance test passed: one estate runner executes the actions
layer end to end on Forgejo 15.0.12 (hosting01-kit, run 143074,
"CHECKOUT OK"). Forgejo Actions is already proven on this instance by
QuestHive (composite actions) and the KP, Rankhub and BlocMarket stacks.
GitHub currently hosts real CI for 320 repos; 281 consume estate kit
reusable workflows; 148 repos carry dependabot configs.

## Decision

1. **Origin flip, cohort-wise.** Forgejo (forgejo.wyattau.com) becomes the
   dev origin: PRs, required checks, releases and publishing. GitHub
   becomes a read-only push-mirror; human pushes there are declined by
   branch rules. Public canonical URLs (Cargo `repository`, docs links)
   stay on the GitHub mirror; crates.io publishing moves to Forgejo
   runners with the token under the estate-keys pattern.
2. **Actions-layer kit runners** on hosting01 under docker-ce >=29 (node24
   JS actions fail with `read ENOTCONN` under docker <=26; recorded in
   ADR-0023's 2026-12-15 update). The kit contract ports as `kit-fj-v1`
   (frozen-major per ADR-0031). `Swatinem/rust-cache` is GitHub-cache
   coupled and is replaced by a persistent `CARGO_TARGET_DIR` volume;
   toolchains come from pinned images, not toolchain actions.
3. **Gates are linux-only.** CI-CORE gains the line: gate OS = linux;
   multi-OS is repo-owned exception scope (ADR-0032) and never a kit
   input. Extra-OS runners are provisioned only on a product requirement.
4. **Renovate replaces dependabot per cohort** at flip time: self-hosted
   on hosting01, encoding ADR-0020 cooldowns and the ADR-0031 SHA-bump
   flow; never both bots on one repo. dependabot ends with the mirror's
   Actions; its 148 configs convert cohort by cohort.
5. **Trackers stay split.** Linear remains the execution layer, Forgejo
   issues become the ops surface for CI and infra, and GitHub issues
   freeze with a pointer notice (usage is sparse: clawdius 12, fresco 5
   open; no bulk migration).

## Consequences

- The billing wall is removed by construction: GitHub Actions is disabled
  as cohorts flip and mirror repos consume zero minutes.
- Mirror freshness is a monitored invariant: hourly origin-vs-mirror SHA
  equality runs in the sys-check family; divergence alerts and blocks the
  cohort's flip completion.
- The 9 open em-dash PRs and CivitForge PR #24 carry over with their
  cohorts; their fixes are already on branches.
- Runner capacity: hosting01 is primary (2-4 runners), the NAS runners
  are overflow, and a watchdog joins sys-check. Single-host blast radius
  is accepted for the pilot and revisited at kit-fj-v1 graduation.
- Rollback: while mirrors stay fresh, any cohort can return to GitHub
  origin by re-enabling Actions. The mirror guarantees the code never
  left.
- Sequencing: pilot cohort of 5 repos (tier-c crate, tier-b with
  testcontainers, docs consumer, wasm crate, dependabot-heavy crate),
  then the 281 kit callers, then the remainder. ADR-0023's 2027-02-27
  review inherits this ADR as the standing decision.
