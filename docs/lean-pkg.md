# LEAN-PKG: Lean proof packages (packaging, rigor, reuse)

> **Status: PROPOSED (v0.3.0, 2026-12-22).** v0.1.0 established the
> package model when the estate extracted `clawdius-spec` from `clawdius`
> and unified the toolchain baseline at v4.35.0 (game-spec,
> clawdius-spec). v0.2.0 added elaboration isolation (LP-9..LP-13).
> v0.3.0 adds the trust surface, layering, cascade budget and statement
> manifest (LP-14..LP-17) and makes LP-2 exceptions fail closed.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `scripts/check-lean-pkg.py` |

## The rule

Every Lean proof in the estate lives in a Lake package that follows this
standard, so proofs are reusable the way crates are: one implementation,
many consumers, pinned claims.

## The failure this addresses

Before LEAN-PKG the estate held 23 proof modules (~5.3k LOC) embedded in
one Rust repo, invisible to its sibling worktrees and unindexable by
Reservoir; one module (`TestFold.lean`) was not built by any lib target
and had gone unverified. Proof logic duplicated the failure mode the
estate already fixed for Rust crates.

## The rebuild unit

A Lake package is the reuse unit; a **module** is the re-elaboration
unit. Editing any line of a module re-elaborates that whole module, and
any change to its olean invalidates every module that imports it,
transitively. Semantic equivalence does not help: proof irrelevance is a
property of the logic, not of Lake's content-hash invalidation, so the
build cannot see that only a proof term changed while its statement
stayed identical.

The invariant the estate targets is therefore: one edit re-elaborates
exactly one module, plus the modules that depend on its *interface*. A
proof edit re-elaborates one module. A statement edit is a breaking
change and may re-elaborate everything downstream.

Measured 2026-12-21 with `scripts/lean-import-graph.py`:

| Package | Modules | Internal import edges | Worst cascade |
|---|---|---|---|
| `clawdius-spec` | 23 | 0 | 0 (every edit is one module) |
| `game-spec` | 3 | 3 | 2 |
| `morph` | 333 | 692 | 215 (65% of the package rebuilds when `Morph.Core` changes) |

`morph` also carries 80 modules over 400 lines (38 over 800, 9 over
2000). Its proof layer is 32 modules and 40,581 lines: 23 of them over
400 lines, 7 over 2000, worst `Morph.Proofs.Branch.LoopBodyRun` at 4466.
Isolation is a property of structure, not of care.

## Requirements

Every requirement names its evidence class (SM-4): `GATE` (executable
check decides), `TEST`, `MEASURE`, `REVIEW`.

### LP-1 Package metadata (GATE)

A Lean package MUST declare in its `lakefile.toml`: `name`, `version`,
`description`, `license`. Reservoir reads these fields; missing fields
make the package invisible or mislabelled on the registry.

Evidence: `scripts/check-lean-pkg.py` checks the fields exist.

### LP-2 Toolchain pin (GATE)

A Lean package MUST pin `lean-toolchain` (`leanprover/lean4:vX.Y.Z`).
The fleet baseline is **v4.35.0**. Drift from the baseline is a defect:
proofs are version-fragile, and a mixed-baseline estate cannot share
olean-level guarantees. Toolchain bumps are PRs with a full green build;
never a direct push to main.

Evidence: `scripts/check-lean-pkg.py --baseline` fails on drift; the
fleet hourly check (`sys-check`, warn-only until 2026-11 migration
completes) reports drift across the dev tree.

### LP-3 Zero-sorry gate (GATE)

CI MUST fail on any `declaration uses 'sorry'` warning, not merely on a
non-zero build exit. The canonical gate:

```yaml
lake build 2>&1 | tee build.log
! grep -q "declaration uses" build.log
```

Evidence: the CI workflow in each package contains the grep; the oracle
checks for its presence.

### LP-4 Postulate inventory (REVIEW)

Every `axiom` declaration MUST be listed in the package README with a
one-line justification, and the README MUST state the `native_decide`
count with the reason each use survives. Zero sorries is the floor;
the inventory is the honest statement of what remains trusted.
Provable axioms are proven in follow-up PRs, not excused.

Evidence: `REVIEW` checklist item; the oracle verifies the README
section exists when the source declares axioms.

### LP-5 Import-free modules (REVIEW)

Proof modules MUST NOT import each other and MUST NOT be co-elaborated
(umbrella files that `import` every module are forbidden: duplicate type
names across modules are intentional, and merging environments turns
restatement into collision). Cross-file concepts are restated and tied
by enumeration theorems. Reuse happens at the package level.

Evidence: `REVIEW`; the clawdius-spec extraction demonstrated the
collision (two modules each declaring `ResourceLimits`, legal
separately, a build error merged).

### LP-6 Roots gate (GATE)

Every proof file MUST be reachable from a build target: an explicit
`roots` entry in `lakefile.toml` (or a `[[lean_lib]]` entry in the
clawdius legacy shape). A file no target builds is hand-checked, not
proven: that is how stale proofs survived (`TestFold.lean`, ungated
for its whole life).

Evidence: `scripts/check-lean-pkg.py` lists files under the library
source dir that no root covers and fails on orphans.

### LP-7 Claims are pinned by version tags (GATE)

A proof package MUST publish releases as `v`-prefixed git tags. Consumers
MUST pin an exact tag (`rev = "v0.1.0"` in `[[require]]`), never a
branch. A tag is a claim pin: theorems at that rev are verified and
frozen. Bumping the pin is a PR in the consumer with a green build.

Evidence: `scripts/estate-audit.py` records exact pins for crates; the
same claim discipline applies to `[[require]]` revs (oracle checks the
pin shape in consumers that declare one).

### LP-8 Reservoir shape (MEASURE)

A public proof package SHOULD carry the LP-1 metadata, an Apache-2.0 or
MIT `LICENSE`, and a README stating the rigor contract, so Reservoir
indexes it correctly. Adoption is measured by the package appearing in
`reservoir.lean-lang.org` search (crawl latency: days, not instant).

Evidence: `MEASURE` at the next estate review: record indexed/not per
package with the query date.

### LP-9 Interface/proof split (GATE)

A proof module MUST NOT be imported by a module outside the proof layer
or the test layer. The proof layer is any module under a `Proofs/`
directory or named `proof_*`. Downstream code (including another proof
domain) imports the interface module: the module that states the
definitions and theorem statements. The proof module that proves them is
a leaf.

The interface is the package's public claim surface. Changing a
statement is a breaking change: it MUST be visible as a statement diff
in the PR, never smuggled inside a proof edit.

Evidence: `scripts/check-lean-pkg.py` parses the import graph and fails
when a non-proof module imports a proof module.

### LP-10 Module budget (GATE)

One module is one re-elaboration unit, so size is cost. A proof module
MUST be at most 400 lines; any module MUST be at most 800 lines. Split by
theorem family, not by moving comments. An over-budget module is a defect
even when it builds: every later edit pays the whole file again.

Evidence: `scripts/check-lean-pkg.py --max-proof-lines/--max-lines`
reports over-budget modules. The measured backlog is recorded in the
migration table, not excused.

### LP-11 Import minimality and capstone quarantine (GATE)

- A module MUST NOT import its own package umbrella root (the library
  name itself): the umbrella couples it to the whole package.
- An aggregator (a proof module importing 5 or more proof modules) MUST
  NOT be imported by another proof module. Aggregators are capstones:
  they sit at the top of the DAG and nothing sits above them.
- A proof module MUST NOT import another proof domain's module (domain =
  first path component under `Proofs/`). A fact shared across domains
  moves to an interface module or a shared proof package (LP-13).

Evidence: `scripts/check-lean-pkg.py`. `scripts/lean-import-attribution.py`
reports imports that cite nothing declared in the imported module: a
lead for removal or narrowing, never a verdict (Lean has no per-import
namespace, so a zero-hit import may still provide names transitively;
removal is verified by a build).

### LP-12 Affected-set CI and olean cache (GATE)

CI MUST build the affected set: changed modules plus their transitive
importers, computed by `scripts/lean-import-graph.py --changed`. Under
LP-9 a proof edit has an empty importer set, so it builds exactly the
edited module. CI MUST also cache `.lake/build` keyed by the
`lean-toolchain` pin and the dependency revs (`lake-manifest.json`): an
olean built under a different toolchain or dependency pin is not the
same olean.

A full rebuild on every pull request is a defect: it spends exactly the
elaboration LP-9 and LP-10 exist to avoid.

Evidence: the workflow contains the affected-set computation and a cache
step keyed on toolchain plus manifest; the oracle reports a missing one.

### LP-13 Shared proofs are published packages (REVIEW, MEASURE)

A proof needed by two or more repositories MUST live in its own Lake
package: one implementation, many consumers, exactly like a crate. It is
named `<domain>-spec` or `<domain>-proofs`, carries LP-1 metadata, a
README `## Consuming` section, `v`-prefixed tag pins (LP-7), and is
published to Reservoir when public. Copying a proof module between
repositories is a defect; so is a consumer pinned to a branch.

Catalog (the registry of shared proofs):

| Package | Toolchain | Consumers | Pinned rev |
|---|---|---|---|
| clawdius-spec | v4.35.0 | clawdius, clawdius-driver, clawdius-maint | v0.2.0 |
| game-spec | v4.35.0 | none yet (Reservoir-indexable) | v0.1.0 |

Evidence: `REVIEW` of the catalog; `scripts/check-lean-pkg.py` requires
the README section on `*-spec`/`*-proofs` packages and exact pins on git
requires; `MEASURE` at estate review: package indexed on Reservoir.

### LP-14 Trust surface (GATE)

`admit` is forbidden. Every `axiom`, `partial def`, `unsafe` declaration,
`@[implemented_by]` and `set_option maxHeartbeats` override MUST be
inventoried: axioms in the README (LP-4), everything else in AGENTS.md
with a one-line justification. An elaboration override is not unsound,
but it hides cost, and an uninventoried one is a budget escape hatch.
The oracle reports the counts per package so the surface is never
invisible. `sorry` stays LP-3's gate.

Evidence: `scripts/check-lean-pkg.py` scans the source and reports each
count.

### LP-15 Layering (GATE)

A test module MUST NOT be imported by any non-test module, and a proof
module MUST NOT import a test module. Tests are leaves: they consume the
tree and nothing consumes them. Together with LP-9 this makes the layering
total: production <- interface <- proofs <- tests <- executable.

Evidence: `scripts/check-lean-pkg.py` on the import graph.

### LP-16 Cascade budget (GATE)

A module's cascade (every module rebuilt when it changes) MUST be at most
100 unless an ADR records why. This is the budget LP-9 and LP-11 serve;
line budgets do not bound it. Measured 2026-12-22: `Morph.Core` has a
cascade of 215 of 333 modules.

Evidence: `scripts/lean-import-graph.py --cascade-budget` and the
oracle's `--cascade-budget`.

### LP-17 Statement manifest (GATE)

A package MAY commit `lean-statement-manifest.json` (estate.data kind
`lean-pkg.statement-manifest`). When present, CI MUST run
`scripts/lean-statement-hash.py --check` and any drift is a
breaking-change review: a proof edit cannot silently change a statement.
The hash covers the statement text (comments and whitespace normalized),
so proof bodies and comment edits do not churn it.

Evidence: the oracle invokes the check when the manifest exists.

## CI template

`templates/lean-ci.yml` is the estate shape LP-12 and LP-17 assume:
statement manifest check, split caches, affected-set PR builds, and a
proof gate that fails on a non-zero build exit, not only on the sorry
grep. It is copied into a repository and its actions pinned to SHAs;
copying keeps a repository from needing cross-repo credentials.

## Exceptions

Declared per package in its AGENTS.md, owned by the package owner, dated,
and fail-closed: an expired exception fails the oracle. The LP-2 form is
`LP-2 exception: <reason> expires YYYY-MM-DD`; until that date the oracle
does not report toolchain drift for the package, after it the drift line
says EXPIRED. Current known exceptions: `morph` (v4.27.0, active Stage-C
WIP; bump tracked by its own loop), clawdius worktree branches (4.28.0
historical states; clear on merge to main).

## Migration

| Step | Owner | Done |
|---|---|---|
| Extract clawdius proofs → clawdius-spec v0.1.0 | 2026-11-22 | ✓ |
| clawdius consumes via pinned require, sorry-gate CI | 2026-11-22 | ✓ |
| game-spec metadata (LP-1) | 2026-11-22 | ✓ |
| clawdius-spec → v4.35.0 (LP-2) | 2026-11-23 | PR open |
| morph → v4.35.0 | morph loop | pending (WIP freeze) |
| sys-check drift scan live | 2026-11-23 | PR open |
| Reservoir indexing visible | next crawl | pending |
| `lean-import-graph.py` in canon (LP-9/10/12 support) | 2026-12-21 | ✓ |
| LP-9..LP-13 PROPOSED | 2026-12-21 | ✓ |
| morph affected-set CI + olean cache (LP-12) | morph loop | pending (full rebuild today) |
| morph proof layer: 23 modules over 400 lines (LP-10) | morph loop | pending (measured 2026-12-21) |
| morph proof imports by non-proof modules (LP-9) | morph loop | pending (measured 2026-12-21) |
| morph statement manifest committed (LP-17) | morph loop | pending |
| morph trust-surface inventory: 2 partial defs (LP-14) | morph loop | pending |
| morph cascade budget: 5 modules over 100 (LP-16) | morph loop | pending |
| `lean-statement-hash.py` in canon (LP-17 support) | 2026-12-22 | ✓ |
| LP-14..LP-17 PROPOSED | 2026-12-22 | ✓ |
| `templates/lean-ci.yml` in canon | 2026-12-22 | ✓ |
| clawdius-spec + game-spec: manifest, cache, affected set | 2026-12-22 | PR open |
