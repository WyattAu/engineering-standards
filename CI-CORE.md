# CI-CORE: the CI/CD contract for estate repositories

> **Status: PROPOSED (v0.1.0, 2026-12-12).** Ratification: ADR-0030.
> Gate: `scripts/ci-audit.py` (advisory via `rust-kit.yml` `ci-audit` job;
> graduates per LOOP.md after one loop). Related: OMNI-CORE.md invariant 10
> (zizmor), `check-pin-consistency.py`, `audit-repo-settings.py`, ADR-0023
> (Forgejo).

**Applies to:** every estate repo with `.github/workflows/` (345 of 398 as
of 2026-12-12). Upstream forks (as marked in `estate.yml`) are outside
scope for C1/C2 and are reported separately, never counted into the
graduation totals (ADR-0032).

## Why this standard exists

The 2026-12-12 estate audit measured the estate's own contract being
honoured only partially: 200 workflow files call the shared kit workflows
and those are clean, but 339 of 345 repos carry at least one finding
(590 HIGH, 1,819 MED). The kits were never the problem: adoption and
defaults were. Every rule below exists because a named failure was
measured, not imagined:

| Measured failure (2026-12-12) | Rule |
|---|---|
| 396 workflow files run with the default write-all GITHUB_TOKEN | C3 |
| 116 kit callers on mutable `@main` (kits have no release channel) | C2 |
| 78 files interpolate `${{ secrets.* }}` inside `run:` | C3 |
| 1,708 jobs without `timeout-minutes` (360 min hang default) | C4 |
| 63 Cargo repos fully inline (pre-template, never migrated) | C1 |
| 48 cargo workflows with zero caching (est. 800-1,200 paid min/day) | C4 |
| EvergreenImageRegistry: two daily security scans both at 06:00 UTC | C5 |

## Rules

### C1 Consumption

**MUST.** A repo building language X calls the shared kit reusable
workflow (`rust-kit`, `cpp-kit`, `go-kit`, …) for its standard gates.
Inline setup blocks that duplicate kit jobs are review-blocking. One
`ci.yml` caller file per repo; additional workflow files must be
`workflow_dispatch`-only or scheduled (never push-triggered fan-out).

**SHOULD.** Repeated setup across files extracts to a local composite
action (`.github/actions/`); dissect is the reference pattern (39 local
`uses:./` calls, 4 composite actions).

### C2 Pinning

**MUST.** Third-party actions pin a full 40-char SHA with a version
comment (`actions/checkout@<sha>  # v7.0.1`). Kit reusable workflows pin
a release tag (`rust-kit.yml@kit-v1`), never `@main`/`@master`.

**Release channel:** engineering-standards tags kit contracts
`kit-v<major>` (moved only for breaking input/output changes, documented
in CHANGELOG.md). Callers upgrade by re-pinning; Dependabot's grouped
`github-actions` ecosystem proposes the SHA behind each new tag.
Cross-repo one-SHA-per-action consistency is owned by
`check-pin-consistency.py` (Loop 26); this rule is the per-repo floor.

### C3 Least privilege and secret hygiene

**MUST.** Every workflow declares `permissions:` (top-level, or
job-level on every job). Minimum is `contents: read`; publish and deploy
jobs declare exactly what they use.

**MUST.** Secrets are passed through `env:` indirection, never
interpolated inside `run:` (a single echo, command error, or set -x
prints them into the log).

**Operator runbook (org level):** GitHub org → Settings → Actions →
General → Workflow permissions → **Read repository contents and packages
permissions** (default). This makes write-all the exception instead of
the estate-wide default and shrinks every missed `permissions:` block
from repo-write to read. Per-repo `permissions:` blocks remain required
(C3) because the org default is invisible in review.

### C4 Time hygiene

**MUST.** Every job sets `timeout-minutes` (default 30; tier-A test jobs
may raise it). A job without one hangs for 360 minutes.

**MUST.** Compiled-language jobs declare a cache (`rust-cache`,
`actions/cache`, or `sccache`) or call a kit workflow that does.

**MUST.** Push/PR workflows set `concurrency` with
`cancel-in-progress` (estate-wide: 639/641 already comply; keep it).

**SHOULD.** `cargo fmt --check` rides in the lint job, not its own
full-toolchain job; builds use `--locked`; CI never runs `cargo update`.

### C5 Modularity and sprawl

**MUST.** Build variants route through one reusable workflow with thin
callers (EvergreenImageRegistry's `_build-reusable.yml` bypassed by 4 of
its 8 build variants is the named anti-pattern).

**MUST.** A scheduled pair that runs the same job at the same time is a
finding: merge or stagger (two daily security scans at 06:00 UTC daily
is the named instance).

**SHOULD.** Disabled workflows use the `.disabled` filename suffix
(EvergreenImageRegistry convention), never commented-out YAML.

### C6 Meta: the standard-bearer complies

**MUST.** Gate OS is Linux. The kit's gates run on Linux runners only; a
multi-OS gate is repo-owned exception scope (ADR-0032), never a kit
input (ADR-0035). Extra-OS runners are provisioned only on a product
requirement. On Forgejo runners the kit is configured by inputs, never
by a second file: `install-toolchain: false` + `use-cache-action: false`
+ `target-dir` + `harden-runner: false` is the self-hosted invocation
(one kit file, both forges).

**MUST.** engineering-standards consumes its own patterns: composite
actions for repeated setup, a Makefile with the verb set, kit files free
of inline duplication (measured 2026-12-12: no Makefile, dtolnay pinned
17x in `rust-kit.yml` alone, Swatinem 10x across kits).

### C7 Enforcement (CI-of-CI)

**MUST.** `scripts/ci-audit.py` is the machine check for C1-C5. It is
wired advisory into `rust-kit.yml` (`ci-audit` job, scans the caller's
workflow files), graduates to gating after one loop (LOOP.md), and
exits 1 under `--strict` on any finding. Gate wiring rule: scripts are
canonical; workflows call them (AGENTS.md contract 5).

## Out of scope (owned elsewhere)

- Injection and third-party pin scanning: zizmor (STANDARDS-INDEX
  workflow-security row, OMNI-CORE 10).
- One-SHA-per-action across repos: `check-pin-consistency.py`.
- Branch protection, secret scanning settings: `audit-repo-settings.py`.
- Forgejo mirrors: ADR-0023.

## Adoption baseline (2026-12-12, full estate scan, 8.3 s offline)

| Metric | Value |
|---|---|
| Repos audited | 345 |
| Repos with ≥1 finding | 339 |
| HIGH findings | 590 (permissions 396, kit-pin 116, secrets-inline 78) |
| MED findings | 1,819 (timeout 1,708, consumption 63, cache 48) |

First-run graduation contract (measured 2026-12-13, loop 1): 345 → 346
repos audited; 339 → 67 repos with findings; HIGH 590 → 39; MED 1,819
→ 219 (kit-pin 116→3, permissions 396→35, timeout 1,708→136,
secrets-inline 78→1, consumption 63→41). The advisory job flipped to
gating on 2026-12-13 when HIGH crossed below 50, per the loop contract
("HIGH < 50 or one loop elapses, whichever first"); a red `ci-audit` job
is now the intended response to a new finding.
