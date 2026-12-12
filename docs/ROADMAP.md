Status: LEDGER
# Estate roadmap 2027–2031: adoption, breadth, and the proof-carrying estate

Status: proposed 2026-12-10 · supersedes the 2026-11-29 roadmap (preserved verbatim in
`docs/ROADMAP-2026.md`; Parts 1–7 closed there, Part 8 carries forward) · review cadence:
quarterly at the Q4 sweep · origin: perf/memory audit 2026-12-09 (279-repo sweep, 5 audit
lanes, 15 fix lanes; every number below was measured that week, not remembered).

One dependency carried from the superseded roadmap, inverted: the 2026 program built the
measurement plane and proved the estate asserts correctness exceptionally well. The 2026-12-09
audit measured what happens next: **adoption, not construction, is the bottleneck**.
percentile-kit existed with ~4 consumers of ~100 repos; no service could emit request-path p99;
criterion benches used toy inputs everywhere but CivitForge; a shared unpinned runner made
every rust-kit iai gate silently vacuous. 2027 makes adoption universal. 2028 makes the
estate's outputs breadth-real (releases, images, dashboards). 2029 makes claims
proof-carrying and SLO-backed. 2030 automates the loop. 2031 publishes the result.

---

## How to read this roadmap

**Sprint anatomy.** A sprint is a 2-week loop (`LOOP.md` protocol) with four fixed parts:

1. **Contract**: one sentence, verifiable, written before work starts.
2. **Workflow**: the numbered steps below; deviations require stating the deviation first.
3. **Gates**: blast-radius tier per the standing rules (T1 lightweight, T2 full suite +
   dirty-machine, T3 asm/sanitizers/constraint-space). Advisory for exactly one loop, then
   graduate (never a resting state).
4. **Evidence**: the artifact that proves the contract, namely bench numbers vs measured noise
   floor, budget files, CI run, ledger row. Honest negatives are first-class outcomes
   (precedent: simd-tokenizer AVX2 rejected at 1.2–1.5× against a 2× bar, evidence committed
   rather than the code).

**Standing workflow (every sprint, no exceptions).**

```
1. Locate before read: grep the symbol, read ±40 lines; worktree isolation for parallel lanes.
2. Smallest falsifying test first (failing test, bench, or audit query).
3. Implement ≤ one PR-sized step; no drive-by reformatting; foreign WIP untouched.
4. Gate at the blast-radius tier; advisory one loop → graduate.
5. Measure: iai counters (deterministic), criterion vs noise floor, dhat budgets,
   percentile runtime capture, and the claim names its tier.
6. Adopt or retire; ledger row in this file's year table; CONSUMERS registration;
   estate-integration composition for published kits.
7. Multi-session safety: estate-commit guard, no force-push, stash hygiene (O-9 rules).
```

**Numbering.** `27Q1-S1` = year 2027, quarter 1, sprint 1. Six sprint slots per quarter; the
sixth slot is always the standing loop (hygiene, sweeps, carry-over burn-down) and is not
enumerated. Far-out years carry quarter themes, not sprint contracts; contracts are written
at the start of the quarter that owns them, from that quarter's measured state.

**WIP limit.** One sprint contract per session; one repo per lane; the audit-lane pattern
(disjoint repos, one writer, gate-and-push) is the default execution shape.

---

## 2027: year of adoption (measurement becomes universal)

Theme: the audit proved infrastructure exists and consumption doesn't. Every sprint moves a
built-but-unconsumed asset to load-bearing. Nothing new is built until the freeze gate says so.

### Measured anchors (2026-12-10)

| Anchor | Value | Source |
|--------|-------|--------|
| percentile-kit runtime consumers | 3 repos + hosting-api/trade-tester/ferro wired (publish pending) | audit wave 1 lane A/F |
| Services able to emit request-path p99 | 3 of 12 (ferro, kestrel, hosting-api) | services audit |
| Bench inputs at dataset scale | 4 repos (CivitForge, dbc-parse, a2l-parse, sheet-engine) | parsing audit + wave 2 |
| iai gates actually executing | all rust-kit repos (was: silently 0; unpinned runner, fixed in W3/W11/W12) | W3/W11/W12 |
| Kits on crates.io without release CI | 1 (percentile-kit; manual publish) | W4 |
| PGO lanes proven in CI | 1 (clawdius, run 48343079200, 1h14m) | W8 |
| Owner decision queue | 6 items (pricing contract, chrono→jiff, machete flip, E-3 wire-kit, EvergreenShims slice, eventbus store bump) | ROADMAP-2026 Part 8 + wave reports |

### 27Q1: publish the plane, prove PGO, clear the decision queue

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 27Q1-S1 | percentile-kit 1.1.0 is on crates.io and ferro/kestrel speak native p999 | owner runs `cargo publish --all-features` on `1c555c5` → consolidate ferro local `Budget.p999` ext + kestrel `[[budget999]]` → native fields → gate runs green | budget gates read native fields; local schemas deleted |
| 27Q1-S2 | PGO evidence review: clawdius run artifact vs release binary | benchmark the PGO artifact on the bench workload set, diff vs release build; if ≥3% on hot benches, extend lanes to crawlkit + trade-tester (workload = bench set, same pattern); else document and stop | ADR-or-note records the measured delta; extension decided by that number |
| 27Q1-S3 | alloc-kit `*.budget` files on the 9 kit leaves | audit each leaf's hot path alloc count → write budget → `budgets` input in rust-kit CI → advisory one loop → graduate | 9 leaves gate on allocation; budget numbers on the audit page |
| 27Q1-S4 | bench runner workstation (M-2 residual) | self-hosted runner install, label `bench`, taskset core pin + performance governor; route tier-A bench jobs via rust-kit `bench-runner` | criterion wall-clock reproducible across runs (measured: same-bench spread < noise floor) |
| 27Q1-S5 | Forgejo ADR-0023 executed (deadline 2027-02-27) | owner verification of CI-standby → ADR finalized → either hot-standby designation or mirror-only demotion executed in 18 `.forgejo/` repos | ADR status: decided; tree matches it |
| 27Q1-S6 | standing loop | estate-audit drift burn-down, carry-over list (EvergreenShims slice, tailscale enrollment), 14 pre-existing red repos triaged into sprints | audit page: no unattributed reds |

### 27Q2: dataset-scale truth and runtime tails

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 27Q2-S1 | every bench-having repo parses realistic inputs | apply the CivitForge 1K/10K/100K pattern (generator-in-bench, no checked-in blobs); repos from the parsing audit first (tokenkit, delta-kit, cas-kit, blobkit, fetchkit, validkit, graceful, healthkit) | no bench in the estate measures only toy inputs; bench README states input scale |
| 27Q2-S2 | p99.9 runtime capture in the 4 latency services | percentile-kit `record()` at trade-tester replay→receipt (done), ferro handler (done), kestrel ingest (gate only → add runtime), hosting-api (done); wire eventbusd + flagsd dispatch loops | 6 services emit p50/p99/p99.9; budget files gate regressions in CI |
| 27Q2-S3 | PERF-SLO.md tells the truth | replace mean-as-P50 columns with percentile-kit post-processing; P99.99 column only where window ≥10k samples (honesty rule from the kit docs) | SLO doc columns map 1:1 to measured tiers; no criterion-mean placeholders |
| 27Q2-S4 | mimalloc trial verdict (W7 numbers) | run eventbusd mem-harness 3× (system vs mimalloc), decide adopt/decline per measured RSS delta + allocation profile; if adopted, feature flips default-off → on in deploy config only | ADR-or-note with the RSS table; daemon allocator policy written |
| 27Q2-S5 | shm-rings gets its first consumer | the audit found the estate's ring primitive used by none of the 9 hot-path repos: port peregrine inbox or morph channel to shm-rings (bounded ring, documented drop policy) | one production consumer registered in CONSUMERS; bench proves no regression |
| 27Q2-S6 | standing loop | Q2 redundancy sweep (M-14 quarterly), March kit-freeze gate verdict recorded, drift burn-down | freeze lifted-or-extended decision written with sweep evidence |

### 27Q3: breadth (releases, images, caches)

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 27Q3-S1 | O-5: next 5 releases through release-kit | release-plz → release-gate.py → SBOM → attestation → GH publish, one repo at a time starting with the kits (percentile-kit first: it also fixes the manual-publish gap) | 5 releases with provenance + SBOM; release-kit `docs/` updated from practice |
| 27Q3-S2 | M-11: platform-factory adoption begins | pick the 5 most-built Dockerfile repos; pf plan → freeze → build → verify; delete hand Dockerfiles on green | 5 repos image via platform-factory; hand Dockerfiles gone; runbook for the rest |
| 27Q3-S3 | M-13: shared compile cache | NAS-backed sccache (or deepened GH cache) on all 3 runners; measure cold/warm delta on a standard repo | measured compile-time delta recorded; runners warm by default |
| 27Q3-S4 | E-3 decision executed | owner ADR on wire-kit's zero-dep mandate (keep + omni-sbe builds on enc-sbe, or relax + absorb); either way enc-kit stays the byte-layer leaf | ADR decided; Part 4 ledger row updated |
| 27Q3-S5 | chrono→jiff executed or ADR-declined | owner decision from O-11; if go: sweep chrono call sites (flag-kit, civil-date consumers), jiff migration per repo with date-semantics tests | chrono gone from estate-owned code or the decline ADR records why |
| 27Q3-S6 | standing loop | drift, carry-overs, adoption telemetry (O-4) refresh | audit page current |

### 27Q4: burn-down and the adoption census

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 27Q4-S1 | 14 pre-existing red repos: zero unattributed | triage each into: fix lane / owner decision / justified-red-with-evidence; execute the fix lanes | audit scorecard has no "unknown cause" column entries |
| 27Q4-S2 | adoption census #1 | estate-audit extension: declared vs depended per kit crate; percentile/alloc/budget adoption percentages published on the audit page | every kit crate has a measured adoption number |
| 27Q4-S3 | budget gates graduate estate-wide | flip `budgets` from opt-in to default-on for tier-A repos (one loop advisory first) | tier-A CI fails on allocation regression |
| 27Q4-S4 | year review | this roadmap's 2027 sections get evidence columns; 2028 contracts written from measured state | 2028 table filled; nothing carried silently |

---

## 2028: year of breadth (outputs become real)

Theme: the estate ships. Release breadth, image standardization, dashboards, and the
remaining kit curriculum; every output is something an outside user could consume.

### 28Q1: kit curriculum completion

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 28Q1-S1 | Part 3 remainder: ds-heap, ds-bitset, ds-map seeds | curriculum order from Part 3 table; each: spec → oracle → property → kani (L0) → loom (lock-free) → iai+criterion → dhat budget → publish | 3 crates on crates.io, composed in estate-integration |
| 28Q1-S2 | type-ordered + type-nonempty seeds | same ladder; Lean targets: total-order trichotomy/transitivity (the Part 3 named proofs) | 2 crates live; proof ladder tier recorded per claim |
| 28Q1-S3 | algo-codec: the omni-sbe debt cure | enc-sbe-based codec; ADR-0024 exemption review for the ladder kernel; omni-sbe forward-absorb per E-4 | omni-sbe "composed by nobody" finding closed |
| 28Q1-S4 | benchmark-hub (M-12) lands | result JSON per (repo, bench, commit) with explicit noise floor; regression diff vs parent in CI; VictoriaMetrics feed | a bench regression fails CI by comparison, not by vibe |
| 28Q1-S5 | Grafana estate dashboards | budgets, adoption, percentile tails, release count on one surface | the audit page and Grafana agree on every number |
| 28Q1-S6 | standing loop | Q1 sweep, drift, carry-overs | clean |

### 28Q2: performance as a default

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 28Q2-S1 | PGO default for released binaries | workload library per binary (bench set pattern); pgo.yml graduated from continue-on-error to release-path for clawdius + crawlkit + any repo with a proven workload | released binaries carry profile-use; the two-fake-pipeline lesson (W8) documented in PITFALLS.md |
| 28Q2-S2 | profile canon enforcement | OmniRust-template canon (2026-12-09) becomes a check: repos missing `[profile.release]` canon fail advisory one loop, then gate | zero tier-A repos on default release |
| 28Q2-S3 | loom coverage sweep | every lock-free surface (ds-ring, ds-mpmc, pipe-async, morph runtime, actor-kit) carries a loom model in CI; gaps become sprints | lock-free inventory table with model-per-surface |
| 28Q2-S4 | morph runtime completion | scheduler single-owner pass complete; fiber semantics spec'd in REQUIREMENTS.md; the Mutex-Chase-Lev lesson stays as a PITFALLS row | morph consumes ds-mpmc or its own loom-proven deque, measured |
| 28Q2-S5 | doc-projections automated | gen-agents-md style projections scheduled (AGENTS.md per repo from the registry), turning the parallel-session sweep into a governed pipeline | every repo's AGENTS.md generated, no hand drift |
| 28Q2-S6 | standing loop | Q2 sweep, drift | clean |

### 28Q3: service plane maturity

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 28Q3-S1 | service template: percentile + budgets + health by default | extract the hosting-api/ferro/kestrel wiring into the service template (rust-kit service profile): tracker middleware, budget file, /metrics, graceful shutdown | new services inherit p99 capture by default |
| 28Q3-S2 | eventbusd/flagsd on the template | migrate both daemons; allocator policy from the 27Q2-S4 verdict applies | daemons carry runtime percentiles + budgets |
| 28Q3-S3 | unbounded-memory kill sweep | the audit's daemon pattern (unbounded maps/caches/inboxes): every service inventory gets bounds + eviction policy + a budget test | zero unbounded collections in service trees (audit-checked) |
| 28Q3-S4 | accessctl deny closure | the 2026-11-30 finding: tokenkit release against dalek 5.1.0 (cross-repo semver decision), then accessctl green | RUSTSEC-2026-0620 closed estate-wide |
| 28Q3-S5 | plychart wasm red fixed | interaction_touch_and_pinch (pre-existing since 2026-11-25): chart-interaction fix or justified quarantine with evidence | CI green on main |
| 28Q3-S6 | standing loop | Q3 sweep, drift | clean |

### 28Q4: proof batch #2 and the year close

| Sprint | Contract | Workflow | Done when |
|--------|----------|----------|-----------|
| 28Q4-S1 | kani CI in every kit CI | A3 residual: kani jobs exist only in enc-kit; roll the input to all 9+ kit CIs (model-checking scaffold-default per O-1) | every L0 kit crate kani-verifies in CI |
| 28Q4-S2 | Lean batch #2 | the 5 most load-bearing unproved properties (Part 3 named: penny-safety of type-fixed rounding, quantile monotonicity for algo-stream, Vyukov invariant for ds-mpmc, pipe-async close-edge liveness, ds-ring capacity) | math-kit-proofs or per-kit proofs crates; zero sorry; axiom sweep clean |
| 28Q4-S3 | estate-integration full composition | every published kit composed in estate-integration (currently partial) | composition test suite covers 100% of published crates |
| 28Q4-S4 | year review + 2029 contracts | evidence columns on 2028; 2029 sprint tables written | roadmap updated from measurement |

---

## 2029: year of the proof-carrying, SLO-backed estate

Theme: every load-bearing claim carries its tier (construction witness, property test, kani, loom, or Lean) and every service carries a runtime SLO with a gate. The 2026 slogan
"the estate asserts correctness exceptionally well and measures not at all" becomes
"asserts with proofs, measures with budgets, everywhere".

### Quarter themes (contracts written at quarter start from measured state)

| Quarter | Theme | Sprint shape (indicative) |
|---------|-------|---------------------------|
| 29Q1 | Proof coverage census | inventory every REQUIREMENTS.md claim → tier table; gaps become sprints; axiom-free ratio target set from measured baseline (2026: 10/13) |
| 29Q2 | Lean/kani scale-out | proof batch #3 (numerics: num-linalg residual bounds at Lean tier, math-graph closure theorems extended); kani on L1 crates where alloc-modeling allows |
| 29Q3 | SLO estate | every service: p50/p99/p99.9 budgets in CI + on the audit page; incident runbooks per service (what breaks the tail: the morph/peregrine lock findings generalize into a service checklist) |
| 29Q4 | Redundancy endgame | quarterly sweeps continue; the 2028 census drives merge/retire ADRs; byte-identical groups at (near-)zero for kit-owned concerns |

Standing carry-overs into 2029 (from measured debt, not memory): clock-kit LatencyRing
ds-ring migration (blocked on footprint-neutral slots; see the Part 5 ledger), fresco fork
retirement (owner), pricing-contract decision (D1), eventbus store-backend release bump,
machete tier-A flip if not done in 2027.

---

## 2030: year of autonomy (the loop runs itself)

Theme: the 2026 manual patterns (dependency yanks handled by hand, drift found by remembering, hygiene found manually per O-2/O-3) become scheduled, self-healing
systems with watchdogs, per the fleet rule: "watchdogs over hope".

| Quarter | Theme | Sprint shape (indicative) |
|---------|-------|---------------------------|
| 30Q1 | Hygiene automation completes | O-3 fully landed: tracked-artifact detection, tmpfs watermark, orphan-process report, all gating with runbooks |
| 30Q2 | Dependency plane self-service | yank detection on lockfiles → auto-targeted-update PR (dep-health-fix.py graduated) → advisory merge; response time measured on the audit page |
| 30Q3 | estate-audit as the single plane | drift, debt, adoption, budgets, percentiles, releases on one audit surface; one Telegram/CI signal per finding class; zero manual discovery |
| 30Q4 | crawlkit + osint loops productized | scheduled crawl+compare loops per site (crawlkit schedule), osint-kit pipelines run on timers with evidence logs: the estate's own surface maintained by the estate's own tools |

---

## 2031: year of consolidation and the outside world

Theme: the standard leaves the building. The estate's docs, benchmarks, and proofs are
published artifacts, and the next roadmap is written from a fresh full audit.

| Quarter | Theme | Sprint shape (indicative) |
|---------|-------|---------------------------|
| 31Q1 | External benchmark publication | 1brc-class public comparisons (1brc-rust matures into the estate's public perf showcase); methodology: iai counters + criterion vs measured noise floor, all numbers reproducible from CI |
| 31Q2 | The standard, published | OMNI-CORE + the kit law-first contract written up as a public document/case study; crates.io adoption metrics for the published kits |
| 31Q3 | Proof corpus release | math-kit-proofs and per-kit proof crates public; axiom-free ratio reported; the honest-tier documentation (which claim backs which tier) is itself a published artifact |
| 31Q4 | The 2031 audit + next roadmap | re-run the 2026-12-09 audit class against the 2031 estate; the delta IS the next 5-year roadmap; this file superseded per the standing rule (original preserved) |

---

## Standing decisions carried (owner queue, reviewed every quarter)

1. Pricing contract D1 (clawdius proration truncation): pinned, owner deferred 2026-12-09.
2. chrono→jiff (O-11): scheduled 27Q3-S5; declined-with-ADR is an acceptable outcome.
   Measured scope (2026-12-12): 54 repos with a DIRECT chrono dependency, 70 in lockfiles.
   That makes it a multi-repo program, not a swap; the no-deadline stance stands until
   the owner funds the program.
3. Machete tier-A flip: needs candidates.yml entry (M-8 residual).
4. E-3 wire-kit zero-dep mandate: scheduled 27Q3-S4.
5. EvergreenShims foreign slice: unblocks EvergreenShims percentile migration + W-shims items.
6. eventbus store-backend 1.0.0→publish bump (W1 note): ride the next eventbus release.
7. crawlkit-head mirror kill: recipe documented (W2); archive branch preserves everything.
8. AVX2 tokenizer revisit: only if `forbid(unsafe_code)` posture changes; measured ceiling
   ~1.5–2× (W6 evidence committed).

## Standing rules (unchanged, restated because they govern every sprint above)

- Measure, never assume; every number in this file was measured on its date.
- Never weaken a gate to pass it; threshold changes need an ADR with the measurement.
- Advisory for exactly one loop, then graduate.
- One source of truth per concern; scripts are canonical, workflows call them.
- Decisions get ADRs; superseded text stays visible (`docs/ROADMAP-2026.md` is the precedent).
- Gates must be able to lie: prove entitlement to every claim a check makes.
- No trait merges without law harnesses; no claim without its proof tier.
- No new kit planes until the freeze gate says the sweeps are clean (March 2027 first gate).
- Honest negatives are deliverables (the AVX2 precedent): a rejected path ships its evidence.
