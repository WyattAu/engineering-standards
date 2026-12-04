# Redundancy sweep 2026-12-04 (M-14 re-sweep, Part 8 O-7 opener)

Status: current. Sweep run 2026-12-04 against the November baseline; both
state files use the estate.data v1 envelope via `scripts/datafmt.py`.

## Parameters

| Item | Value |
| --- | --- |
| Script | `scripts/redundancy-sweep.py` (no parameters recorded in the baseline envelope; November run used the documented defaults) |
| Root | `~/dev/src/github.com/WyattAu` (repos with `.git` at top level only) |
| Method | sha256 of every file under 5 MiB; excluded dirs `.git target node_modules vendor dist .turbo __pycache__ .venv venv` |
| Baseline | `~/.local/share/estate/redundancy-baseline.json` (13,378 groups, 2026-11-29T20:19:28Z, kind `engineering-standards.redundancy-baseline`, ver 1) |
| This sweep | `~/.local/share/estate/redundancy-sweep-2026-12-04.json` (13,548 groups, 2026-12-04T19:25:09Z, same kind and ver, written by the script's own `datafmt.save`) |

The November baseline was not modified. The new sweep file keeps the
script's canonical kind, so it is a drop-in future baseline for
`datafmt.load`.

## Result

| Metric | Value |
| --- | --- |
| Groups now | 13,548 (was 13,378) |
| New since 2026-11-29 | 253 |
| Disappeared since 2026-11-29 | 83 |

Verdict: zero new estate-code copy-paste. Every new group is an
infrastructure artifact: repo clones, fleet worktrees, vendored mathlib,
runtime data, or build outputs. The A2 absorption ledger needs no change;
clawdius billing stays justified-not-absorbed (ROADMAP 2026-12-04 stamp).

## New groups by pattern

| Count | Pattern | Evidence | Kit verdict |
| --- | --- | --- | --- |
| 97 | `fresco-xbuild` is a local clone of `fresco` (origin = the local fresco path, same HEAD `5462838`); 736 identical files | `fresco-xbuild/crates/fleet-dash/src/lib.rs` == `fresco/crates/fleet-dash/src/lib.rs` | N/A, clone not copy-paste |
| 45 | `clawdius-driver/.fleet-worktrees/*` mirror the driver tree | 4-way: `clawdius/crates/clawdius-core/src/fleet/gates.rs` plus driver tree plus two worktrees | N/A, worktree mirrors |
| 30 | `clawdius` vs `clawdius-driver` clone drift (driver origin = `WyattAu/clawdius.git`, different HEAD `bbd2150` vs `9d648df`); 1,180 cross-clone groups total | `clawdius/crates/clawdius-core/src/billing.rs` == `clawdius-driver/crates/clawdius-core/src/billing.rs` | N/A, clone drift |
| 30 | trade-tester heartbeat/result runtime data | `trade-tester/data/heartbeats/sr_funding_6h.json` x3 identical | N/A, runtime data |
| 19 | trade-tester hypothesis example DBs | `trade-tester/.hypothesis/constants/*` | N/A, runtime DB |
| 17 | morph vendored mathlib stub modules (intra-repo) | `morph/.lake/packages/mathlib/Mathlib/Analysis/NormedSpace/Real.lean` x4 identical | N/A, upstream vendored |
| 13 | lean-verification-paper build outputs | `main.pdf` == `build/main.pdf` == `submission/working-paper-omnilatex.pdf` | N/A, build artifacts |
| 5 | skygauge evidence snapshots copied across dirs | `skygauge/sample-pack/evidence/latency-ledger.csv` == `skygauge/registry/evidence/latency_ledger_v2.csv` | Accepted: pre-registered evidence snapshots |
| 4 | kit template boilerplate shared by sibling kits | `bench-kit/.github/workflows/ci.yml` == `test-kit/.github/workflows/ci.yml`; `algo-kit/supply-chain/config.toml` == `num-kit/supply-chain/config.toml`; `ds-kit/.gitignore` == `type-kit/.gitignore` | Accepted: template output; centralizing would break per-repo CI ownership |
| 4 | clawdius maintenance run logs | `aileron-maint/.clawdius/maintenance/runs/*/pipeline-dev-loop.jsonl` | N/A, run logs |
| 2 | plychart wasm build outputs | `plychart/packages/solid-chart/pkg/plychart_bg.wasm` == `plychart/crates/plychart/pkg/plychart_bg.wasm` | N/A, build artifacts |
| 1 | LaTeX doc gate script duplicated across lean audit repos | `corpus-verification-gap/gates.sh:12` == `formalization-audit-protocol/gates.sh:12` (em-dash and overfull check) | No kit fits (test-kit is Rust-only); accepted per-paper harness |
| 1 | IDE run configs across lean repos | `main.run.xml` x3 | Accepted boilerplate |
| 1 | Generated Astro content types | `ferro/docs/.astro/content.d.ts` == `solid-fx/.astro/content.d.ts` | N/A, generated |
| 1 | trade-tester `.bak` copies | `trade-tester/data/book/exposure.json.bak` == `exposure.json` | Script bug, see below |

## Findings

1. `EXCLUDED_NAMES` glob entries never match: `redundancy-sweep.py:31`
   lists `"*.bak"` but `redundancy-sweep.py:52` does an exact
   `path.name in EXCLUDED_NAMES` check, so `foo.json.bak` files pass the
   filter. Fix: match with `fnmatch` against the name patterns.
2. Clone-blind sweep: `fresco-xbuild` and `clawdius-driver` are clones of
   estate repos (2,436 identical file groups combined). Any future diff
   against a new baseline will keep flooding with clone noise until the
   sweep resolves each repo's `origin` and tags repos whose origin points
   at another estate repo as clones.
3. Missing dir exclusions: `.fleet-worktrees`, `.lake` (vendored Lean
   packages), `.hypothesis` (runtime DB) are not in `EXCLUDED_DIRS`.
4. Gone groups are divergence, not cleanup: `trade-tester/scripts/*` were
   edited after 2026-11-29 while their `adr/` copies kept the old bytes;
   `crawlkit` moved ahead of the `crawlkit-head` clone (queue tie-break
   fix `a9ca6ec3`). Nothing indicates an unrecorded absorption.

## Proposed A2 worklist (resulting)

1. `redundancy-sweep.py`: switch `EXCLUDED_NAMES` to `fnmatch` matching
   (fixes the `.bak` leak). Small, T1.
2. `redundancy-sweep.py`: add `.fleet-worktrees`, `.lake`, `.hypothesis`
   to `EXCLUDED_DIRS`.
3. `redundancy-sweep.py`: clone-aware grouping. Resolve `git origin`; a
   repo whose origin is another estate repo is reported as `CLONE`, not
   as duplicate groups. Prevents fresco-xbuild / clawdius-driver noise.
4. After 1-3 land: re-run and `--update-baseline` to re-record a clean
   baseline (deliberate noise removal, not absorption; noted here per the
   script's own instruction).
5. No action: kit template boilerplate, skygauge evidence snapshots,
   `gates.sh` x2, IDE run configs. All accepted duplication with owners.

Estimated sweep effort: items 1-3 are one script patch plus a self-test
update in `scripts/test-redundancy-sweep.py`; item 4 is one command.

## Resolution (2026-12-04, same day)

All five worklist items landed in one patch, self-test
`scripts/test-redundancy-sweep.py` extended and green. Method is now
documented in `docs/redundancy-sweep-method.md`. The November baseline
was renamed to `redundancy-baseline-2026-11-29.json` (both records
exist) and the fixed sweep re-recorded the canonical path.

| Metric | Value |
| --- | --- |
| New baseline | 9,686 groups (2026-12-04, clone-aware method) |
| Was | 13,548 in the December sweep record; 13,378 in the November baseline |
| December groups removed | 3,872: 3,736 collapsed by the new excludes and clone identity, 136 dropped because `fresco` moved past the `fresco-phase3` snapshot after this sweep ran (drift, not cleanup; same pattern as finding 4) |
| December groups added | 30: 20 recombined from December bytes, 10 from files this sweep's pass never hashed |
| Clone map | 6 repos resolve to canonical twins: `aileron-gate1`, `aileron-maint` -> `aileron`; `clawdius-driver`, `clawdius-maint` -> `clawdius`; `crawlkit-head` -> `crawlkit`; `fresco-xbuild` -> `fresco` |

## Known, no action (decision register for the next reviewer)

Every pattern below was investigated this sweep and accepted. A future
sweep that re-surfaces them should diff against this table, not
re-investigate. Any NEW group not in this table is a work item.

| Pattern | Evidence | Decision |
| --- | --- | --- |
| `fresco-xbuild` clone of `fresco` | origin = local fresco path, same HEAD `5462838`; 736 identical files | Known clone; excluded by origin-identity grouping since the re-baseline |
| `.fleet-worktrees` mirrors | `clawdius-driver/.fleet-worktrees/*` mirror the driver tree | Known worktree artifacts; excluded dir since the re-baseline |
| trade-tester runtime data | `data/heartbeats/*.json` x3, `.hypothesis/constants/*` x19, `exposure.json.bak` | Runtime state, not code; `.hypothesis` and `*.bak` excluded since the re-baseline, heartbeat groups remain in-scope noise |
| `gates.sh` x2 | `corpus-verification-gap/gates.sh` == `formalization-audit-protocol/gates.sh` (em-dash and overfull checks) | Accepted per-paper harness; no kit fits (test-kit is Rust-only) |
| Kit template boilerplate | `bench-kit`/`test-kit` CI workflow, `algo-kit`/`num-kit` supply-chain config, `ds-kit`/`type-kit` `.gitignore` | Accepted template output; centralizing would break per-repo CI ownership |
| skygauge evidence snapshots | `sample-pack/evidence/latency-ledger.csv` == `registry/evidence/latency_ledger_v2.csv` | Accepted pre-registered evidence snapshots |
| `aileron`/`clawdius`/`crawlkit` maint+gate clones | `aileron-gate1`, `aileron-maint`, `clawdius-maint`, `crawlkit-head` | Known clones; excluded by origin-identity grouping since the re-baseline (discovered while reconciling the new baseline) |
| Origin-less snapshot repos | `fresco-phase3` duplicates `fresco` bytes | Known snapshot, no origin so it keeps its own identity; drift since this sweep dropped 136 stale groups. Next reviewer: either give it an origin or fold its uniqueness back before the next baseline |
| Intra-repo boilerplate and logs | tsconfig/init `__init__.py` across sibling dirs, `.clawdius/maintenance/runs/*.jsonl`, IDE `main.run.xml`, Astro `content.d.ts`, wasm `pkg` outputs | In-scope by method; volume-dominated by per-file boilerplate, no absorption owner. Re-examine only if a kit plane opens for these |
