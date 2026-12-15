# 0036: self-hosted runner scope, routing by repo variable, one workflow source

- **Status**: Proposed
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: ADR-0023 (Forgejo standby), ADR-0030 (CI-CORE), ADR-0034
  (merge queue), `rust-kit.yml` `runs-on` input, `UPGRADE-v17.md`

## Context

The fleet runs its own Forgejo runners (act_runner on hosting01-class
hardware), so GitHub-hosted minutes are a capacity question, not a bill
(measured 2026-12-15: mean 2.8 concurrent runs, time-weighted p95 12,
peak 333 during an estate-wide sweep). The estate also maintains 308
mirror repos that sync from GitHub nightly, and 44 repos carried
hand-authored `.forgejo/workflows` mirrors of their `.github` gates.

Three questions had to be settled together: where CI runs, how a
workflow picks a runner, and whether Forgejo gets its own workflow files.

## Decision

1. **Runner scope follows the trust boundary.** Forgejo runners are the
   CI backbone for private/internal and tenant repos. Public repos with
   fork PRs keep GitHub-hosted runners: an untrusted PR on a runner with
   Docker socket access, estate VPN reachability, or secrets is an
   escalation path, and GitHub-hosted VMs are ephemeral isolation for
   free. A public repo that ever needs self-hosted CI must require
   maintainer approval for first-time contributors and run in a
   locked-down, socket-less container, never the default pool.
2. **Mirrors never run CI.** Actions is disabled repo-wide on every
   mirror; CI runs only on primaries.
3. **Routing is a repo variable, not a file.** Kit jobs resolve
   `runs-on: ${{ inputs.runs-on || vars.RUNNER_LABELS || 'ubuntu-latest' }}`
   (shipped in `rust-kit.yml`, `kit-v1`). Variables are settings, not
   git content: mirror sync cannot carry a routing change, and the same
   pinned kit file is correct on both forges. Labels are routing, not
   trust: on Forgejo, editing repo variables is restricted to repo
   admins; the trust boundary stays rule 1.
4. **`.github/workflows` is the single source.** No generator, no
   `.forgejo` parity files. A `.forgejo/` override exists only where a
   job is genuinely Forgejo-specific: hand-authored, deliberate, never
   generated. Default is zero; the 44 existing mirrors are removed as
   their `.github` gate lands (16 done 2026-12-15).

## Consequences

- Provisioning for runners uses p95 (12), not the peak (333): a mass
  sweep is throttled, not bought for.
- The v17 upgrade must verify the `ci.wyattau.com` receiver handles
  workflow-run webhook events before upgrading (`UPGRADE-v17.md`).
- Shared compile cache is sccache on the runner host with ephemeral
  per-job target dirs; persistent target dirs are rejected as a
  stale-artifact hazard.
- Rejected: per-repo `runs-on` inputs as the primary mechanism (two kit
  variants, or every caller must edit), and generated `.forgejo` files
  (a permanent sync obligation for zero capability gain).

## Amendment 2026-12-15 (after ADR-0035, which governs origin)

ADR-0035 (Accepted, same day) makes Forgejo the estate CI origin and
GitHub a read-only push-mirror, ports the kit as `kit-fj-v1`, and makes
gates Linux-only. Where the records touch: **0035 governs origin and
runner provisioning**; this record still governs the parts it does not
address:

- **Mirrors never run CI**: unchanged, and now stronger (the GitHub side
  runs nothing at all; Actions is disabled on every mirror).
- **`.github/workflows` stays the single source** (Forgejo executes it
  natively); no `.forgejo` parity files.
- **Routing stays a repo variable** (`RUNNER_LABELS`); with one origin it
  simply points at the Forgejo labels.
- **Trust boundary (still open in 0035)**: a Forgejo PR from a fork must
  never execute on a runner holding Docker socket access, secrets or
  estate VPN reachability without maintainer approval and container
  isolation. The origin flip does not remove this hazard; it moves it.

**Disagreement recorded, not resolved**: 0035 replaces
`Swatinem/rust-cache` with a persistent `CARGO_TARGET_DIR` volume. The
stale-artifact hazard argued above stands; a persistent volume is safe
only with per-job workspace resets and branch-keyed invalidation, which
the implementing repo should document. The 2026-12-15 concurrency
measurement (mean 2.8, p95 12, peak 333) remains the sizing input.
