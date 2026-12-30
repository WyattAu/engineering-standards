# 0056: pin-train RUSTSEC extension; advisory waves as cooldown-due automated bumps

- **Status**: Proposed
- **Date**: 2026-12-30
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: ADR-0008 (exact pins), ADR-0020 (dependency cooldown,
  OMNI-CORE 11d), `docs/dependency-response.md` (the advisory runbook,
  Playbooks 1-4 + the O-8 scripted response), `scripts/dep-health-sweep.py`,
  `scripts/dep-health-fix.py`, `estate.yml` (registry of record),
  `scripts/check-cron-collisions.py`, estate-integration pin-train runs
  (PRs #4, #6), perf-audit ledger 2026-12-28/29 (the December wave record)

## Context

pin-train exists and works: a scheduled job emits a `pin-train/YYYY-MM-DD`
branch on estate-integration with PRs of the form "pin-train: N
cooldown-due pin bump(s)", moving exact pins (`=x.y.z`) of estate
first-party crates once their cooldown window (OMNI 11d) has elapsed.
Routine version movement is therefore mechanical.

The advisory path is not. The December 2026 wave (yanked serde 1.0.229,
serde_json RUSTSEC-2026-0649/0650/0659, the pin-project-lite 0.2.19 chain,
tokio RUSTSEC-2026-0386) required five-plus manual agent lanes over two
days. The ledger tally: 150 repos scoped with yanked-lock matches, 126
red-and-yanked, 93 clean-tree recipe-ready, 37 needing extra advisory
triage, 115 fixes landed across 109 distinct repos. Three recorded lessons
show the cost was not the recipe (that was already codified in
`docs/dependency-response.md`) but the orchestration around it:

1. Lanes derived repo lists independently and produced both overlaps
   (RS1/RS2/RS3, resolved by a verification sweep) and 39 misses (closed
   only by RS4 with hand-written explicit lists).
2. Skip conditions (foreign dirty trees, live leases, diverged mains,
   gitignored locks) were re-derived per lane from memory instead of from
   machinery.
3. Detection (`deps-health.yml`, weekly Tue 07:00 UTC) is automated but
   explicitly "never fixes, never opens issues, never pushes"; the gap
   between detection and the runbook is manual labor that scales with the
   number of affected repos.

So the estate holds the recipe (Playbooks 1-4) and a per-repo fixer
(`dep-health-fix.py`, opt-in, never commits or pushes), but no estate-wide,
lease-respecting, scheduled executor for the advisory path. The systemic
fix is to give advisories the same machinery pin-train gives routine
bumps.

## Decision

Extend the pin-train scheduler with a sibling `rustsec-train` job: same
lease and push machinery, different trigger and recipe. Components:

### 1. Trigger (watch job)

A scheduled advisory-db watch (RustSec/advisory-db feed via the
`cargo audit` DB refresh), daily in a distinct cron slot, collision-checked
with `scripts/check-cron-collisions.py` (candidate: Wed 05:00 UTC;
estate-audit is Mon 06:00, deps-health Tue 07:00, security Fri 08:00).
For each new or updated advisory, match against committed `Cargo.lock`
files estate-wide (package + affected version range). A match set of two
or more repos, or any yanked release intersecting an estate lock,
escalates the run to wave mode (batch caps and incident reporting apply).

### 2. Scope computation (one explicit list, never per-lane derivation)

The repo universe comes from `estate.yml`, filtered in order:

a. Committed lock matches the advisory's affected range.
b. Working tree clean and local main identical to origin/main.
c. Repo-lease free (live or foreign-leased repos are skipped with
   evidence, not contended).
d. `Cargo.lock` is committed (repos with gitignored locks cannot be fixed
   mechanically; they go to the decision queue).

Output is exactly one deterministic, sorted repo list published in the
run report before any execution begins. This is the RS4 lesson made
structural: scope is computed once by machinery, never re-derived by
consumers of the list.

### 3. Per-repo recipe (the codified runbook, executed mechanically)

In a worktree on origin/main, per scoped repo:

1. **In-range fix only**: targeted `cargo update -p <crate>` (never a
   full `cargo update`; the imap-chain rule holds: a broad update is
   scheduled work through the cooldown policy, never an incident action).
   Compatibility oracle: `cargo update --dry-run` resolution.
2. **Range-widen exception**: if the lock cannot resolve inside the
   declared requirement, a minimal requirement-floor widening in
   `Cargo.toml` is permitted only when the fixed version stays inside the
   same semver-compatible requirement class. This is the only sanctioned
   `Cargo.toml` edit; any move that changes the requirement class (a
   major bump) goes to the decision queue.
3. **Vet resync in the same commit**: `resync-vet-exemptions.py --write`
   (or `cargo vet import mozilla` + certify for stale stores), gated by
   `cargo vet --locked`. A lock commit without its vet resync is a
   guaranteed second red run (Playbook 4).
4. **No-fix dev-only ignore**: a `deny.toml` ignore in the sieve-kit
   wording (dated, `Owner: WyattAu estate ops`, `Expiry:` 90 days out)
   only when the advisory's own metadata marks the affected usage
   dev-only. Any no-fix advisory with a runtime surface goes to the
   decision queue with a reachability doc (Playbook 3); the executor
   never writes runtime ignores.
5. **Verify before landing**: `cargo deny check advisories` and
   `cargo check --workspace` green. A repo that fails verification parks
   with evidence (it is never landed half-fixed).
6. **Commit hygiene**: exactly `Cargo.lock`, the vet files, `deny.toml`
   when touched, and at most the single range-widened requirement line.
   Never `git add -A`. The fix lands ALONE (one commit per advisory set
   per repo, independently revertable).

### 4. Delivery (per-repo history decides)

Repos with PR-queue culture get a `rustsec-train/<date>` PR; repos whose
recorded history lands dependency fixes by direct push get a direct push
through the repo-lease gate (`push-verified.sh` acquires the lease
automatically; Forgejo-first authority). One in-flight train branch per
repo; a repo already carrying an open foreign PR touching lock or vet
files is skipped with evidence.

### 5. Batch caps

Maximum 25 repos per run (a wave continues on subsequent slots from the
unconsumed scope list), maximum five advisories per repo commit (the
triggering wave's set only), maximum one range-widen per repo per run.

### 6. What stays manual (the decision queue)

Breaking bumps; runtime-surface no-fix advisories (reachability doc per
Playbook 3); repos with gitignored locks; persistently dirty or leased
trees (parked with evidence and re-scoped on the next run, as the
December stragglers were); any requirement move outside the in-range
rule. Queue entries are published in the run report; wave-mode runs also
file an incident record via estate-registries `tools/mk_incidents.py`
(EP-5: records, not prose) once the affected-repo count crosses 25.

### 7. Reporting (wave report artifact + ledger pointer)

Every run writes `rustsec-train/<date>/report.md` beside the pin-train
artifacts: the advisory set, the scope table (repo | matched range |
action taken | skip reason), the fix tally, decision-queue items, and a
pointer to the incident record when one exists. Wave-mode reports are the
ledger the next audit reads; the December wave would have been one report
instead of a five-lane session ledger reconstruction.

## Consequences

**Positive.** An advisory wave becomes a scheduled train run with the
explicit-list discipline that closed the RS4 misses, lease and skip
enforcement done by machinery rather than re-derived per lane, and fixes
landing as alone-commits. Security bumps bypass the cooldown by design,
matching the existing DEPENDENCY-COOLDOWN position on Dependabot security
updates; routine cooldown-due movement stays on the unchanged pin-train
cadence. The runbook stays the human contract; the executor is its
mechanical, gated form (the same relationship `dep-health-fix.py` already
has, extended with scope, lease, and delivery).

**Negative.** The in-range oracle is dry-run resolution and can still
resolve a version that breaks a consumer; the verify step is the
tripwire, and the repo parks rather than landing half-fixed, so a bad
resolution costs a parked repo, not a broken main. Restricting auto-ignores
to dev-only advisories means runtime no-fix waves still need human
triage; the design accepts that cost because a wrongly auto-ignored
runtime advisory masks a live exposure. The watch matches committed locks
only, so repos without committed locks are invisible to detection: that
is the existing 11d lockfile-commit requirement surfacing as a decision
queue entry rather than being silently tolerated.

**Neutral.** estate-integration's pin-train behavior is unchanged; this
ADR scopes the trigger, scope computation, recipe execution, and
reporting only. The executor implementation is a follow-up in
estate-integration and is not part of this decision.
