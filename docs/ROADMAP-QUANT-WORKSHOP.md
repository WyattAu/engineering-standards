Status: SUPERSEDED by docs/ROADMAP-QUANT.md
> **SUPERSEDED (2026-12-10)**: the quant program of record is now
> `docs/ROADMAP-QUANT.md` (dependency-gated, WS-0..WS-I; shipped kits:
> `tape-kit`, `analytics-kit`). This document remains for its unique
> contributions: the time-gate-free evidence contract, the capability
> inventory, and the deterministic sprint anatomy. Kit-plane decisions
> live in `docs/adr/0027-observability-runtime-security-planes.md`.

# Quant Workshop roadmap 2027-2031: the deterministic research program

Status: proposed 2026-12-10 · derives from `docs/ROADMAP.md` (2027-2031) and the perf/memory
audit 2026-12-09 · scope: every piece of estate work whose acceptance is **deterministic**,
oriented toward one destination: a massive quant workshop at scale. Time-gated work (latency
percentiles, throughput SLAs, soak windows, freshness) stays on `docs/ROADMAP.md` and is
out of scope here by construction.

## The time-gate-free contract

A sprint in this roadmap is accepted by evidence that does not depend on wall-clock:

| Evidence class | Tool | Determinism |
|----------------|------|-------------|
| Instruction counts | iai-callgrind | load-independent; valid under any contention |
| Allocation budgets | alloc-kit `*.budget` + dhat | exact counts and bytes |
| Binary size budgets | cargo-bloom/bloat diffs | bytes |
| Proof tiers | construction witness, seeded proptest, kani, loom, Lean | machine-checked |
| Oracle differentials | naive reference vs optimized | byte-identical or bounded-residual |
| Reproducible outputs | fixed seed + fixed input = fixed output | byte-identical replays, renders, reports |
| Hygiene gates | deny/vet/machete/layers/layers-direction | structural |

**Excluded by construction**: p50/p99/p99.9 wall-clock gates, throughput SLAs, RSS-over-time
soaks, freshness age, timing governors, live-load CI legs. Where the 2027-2031 roadmap has a
timing item, this roadmap carries its deterministic complement or explicitly skips it.

## The Workshop: target architecture

One deterministic quantitative research pipeline: data lands as reproducible records,
kernels are proved and budgeted, statistics are canonical and law-tested, backtests are
pure functions over typed money, research is a reproducible bundle, and scale comes from
sharding and instruction-count optimization, not from timing heroics.

| Plane | Concern | Exists today (anchors) | Gap |
|-------|---------|------------------------|-----|
| D: Data | market/event records, datasets, wire frames | `trade-tester/crates/hl-data` (Hyperliquid records); `cas-kit` (content-addressed store); `enc-kit`/`enc-sbe` (wire); `estate.data` (state envelope); `atomic-write-kit` (crash-safe persistence); 1brc-rust (parsing at billion-row scale) | unified replay format; deterministic sharding; checkpoint/resume |
| K: Kernels | algorithms, structures, math | algo-kit (accum/stream/rng/search); num-kit (linalg); math-kit (cat/graph, laws); ds-kit (ring/heap/arena/mpmc); simd-tokenizer; sat-kit | stream/stat curriculum; SIMD kernels beyond tokenizer |
| S: Statistics | estimation, risk, factors | `plychart/crates/plycompute/src/{backtest,blackscholes,cointegration,copula,drawdown,factor,hrp,portfolio,risk}.rs` (VaR historical/parametric, ES, max_drawdown at risk.rs:6-105); trade-tester sim-harness stats (OLS/HAC per audit lane F) | scattered across 2 repos; no law harnesses; no oracle tiers; HAC/OLS unextracted |
| B: Backtest/sim | replay, order books, fills, PnL | trade-tester (revm EVM replay `sim.rs:476`, poolstate-core, amm-core Uniswap V3 TickMath parity, trading-kit); plycompute backtest.rs | pure-sim separation from I/O; order-book engine; ledger-exact PnL via type-fixed; walk-forward/grids |
| R: Research surface | grids, charts, reports, bundles | sheet-engine (recalc engine); plychart (deterministic rendering); docs bundles | notebook workflow; report bundles; dataset versioning UX |
| P: Proofs | tiers per claim | kani 18/18 L0 crates; math-kit-proofs (10/13 axiom-free); loom models (ds-ring/mpmc, pipe-async) | stat laws unproven; numerics proof batches; kani CI breadth |
| I: Infrastructure | release, images, caches, hygiene | release-kit, platform-factory, sccache (planned), estate-audit, sweep tooling | per ROADMAP.md 2027-2028 (all deterministic) |
| A: Agent loop | optimization, collection, replication | clawdius (evolution loop; evaluator pluggable); crawlkit (crawl+compare); gen-agents-md projections | instruction-count evaluators for kernels; research replication agents |

**Standing constraint**: the kit freeze (ROADMAP.md Part 8) forbids new kit repos until the
sweep gate lifts. New statistics/backtest crates therefore land inside existing kit repos
(algo-kit, num-kit, math-kit) or as a conditional new repo gated on the freeze decision.

---

## Work inventory (every deterministic item, by plane)

### S-plane: the statistics canon (highest leverage: exists, scattered, unproved)

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| S-1 | Extract OLS/HAC from trade-tester sim-harness into a canonical stats crate | trade-tester sim-harness stats.rs (audit lane F: "OLS/HAC, not latency") | crate published; trade-tester consumes; oracle differential (closed-form vs iterative) |
| S-2 | plycompute `factor.rs` audit: laws stated, oracle added, budget written | plycompute/src/factor.rs | factor construction is a pure transform: same input frame + seed = same output, property-tested |
| S-3 | plycompute `copula.rs` + `cointegration.rs`: law harnesses | plycompute/src/copula.rs, cointegration.rs | dependence properties (monotone under transforms; Engle-Granger residual symmetry) property-tested, tier recorded |
| S-4 | plycompute `risk.rs` + `drawdown.rs`: exactness contracts | risk.rs:6-43 (VaR/ES), drawdown.rs (max_drawdown:105) | VaR/ES quantile tier = algo-stream nearest_rank (absorb, retire local copies); drawdown path invariants kani-checked |
| S-5 | plycompute `hrp.rs` + `concentration.rs`: determinism contract | hrp.rs (hierarchical risk parity), concentration.rs | tie-broken, sorted-input determinism proven (same matrix = same tree, byte-stable) |
| S-6 | plycompute `blackscholes.rs`: numerics budget + accuracy tier | blackscholes.rs | closed-form vs Monte-Carlo residual bound property; iai budget |
| S-7 | plycompute `montecarlo.rs` + `portfolio.rs`: seeded-reproducibility contract | montecastle.rs naming check, portfolio.rs | fixed seed = identical paths (byte-identical JSON output via json.rs), proptest on estimator convergence |
| S-8 | stat curriculum: bootstrap (seeded), hypothesis tests, robust estimators | new crates in num-kit or algo-kit per freeze rules | each: oracle + property + kani(L0 parts) + iai budget |
| S-9 | stat plane proofs batch #1 | Gauss-Markov theorem (OLS) at Lean tier; ES subadditivity property | math-kit-proofs or stats proofs crate; zero sorry; axiom sweep |

### D-plane: deterministic data and replay

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| D-1 | Replay format v1: one schema for HL/EVM/generic event records | hl-data record types; estate.data envelope; enc-kit frames | schema SPEC.md; encode/decode roundtrip property; hostile-buffer fuzz target |
| D-2 | Byte-identical replay proof | trade-tester replay path (sim.rs) | same record file + same block range = byte-identical receipt dump (reproducibility test) |
| D-3 | Deterministic sharding: partition by key hash, merge by order | 1brc-rust partition pattern; algo-rng seeded streams | shard(replay) split then merge = byte-identical to monolithic run, property-tested on synthetic corpora |
| D-4 | Checkpoint/resume for long replays | atomic-write-kit; estate.data envelope | killed-at-arbitrary-point replay resumes to the identical final state (chaos test) |
| D-5 | Dataset content addressing via cas-kit | cas-kit | every workshop dataset has a content hash; report bundles reference datasets by hash |
| D-6 | Parsing at scale: 1brc patterns into a reusable ingest leaf | 1brc-rust/src | records/sec measured in instructions/byte (iai), not wall clock; corpus fuzz clean |

### B-plane: the backtest and simulation engine

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| B-1 | Pure-sim separation: sim kernel takes records in, receipts out; no I/O inside | trade-tester sim.rs:476 replay_tx_in_block | kernel compiles no_std-adjacent (no fs/net deps); I/O lives in a shell binary |
| B-2 | Ledger-exact PnL: type-fixed money through every accounting edge | type-fixed; double-entry (audit: justified-not-absorbed, 2026-12-03) | penny-safety kani (the A3 named proof); no f64 in accounting paths (layer linter + grep gate) |
| B-3 | Order-book engine on ds-heap | ds-kit curriculum (ds-heap: indexed priority queues, decrease-key = order-book shape) | property: book invariants (bestbid/bestask monotonicity, total quantity conserved); loom if concurrent |
| B-4 | Fill/fee models as pure strategy traits | trading-kit | strategy trait object-safe + deterministic: same state + same record = same action |
| B-5 | Walk-forward splits + parameter grids | plycompute backtest.rs | split/grid enumeration is deterministic (index math, no time); grid runner parallel via rayon with order-independent merge |
| B-6 | Overfitting guards: deflated Sharpe, White reality check as deterministic statistics | plycompute portfolio.rs | property: null-case (IID noise returns) rejects at the documented rate across seeds |
| B-7 | Scenario replay: EVM + HL + order-book under one runner | trade-tester, B-3 | one runner binary, three engines, identical CLI; receipt schema shared with D-1 |

### K-plane: kernel curriculum (deterministic perf work)

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| K-1 | algo-simd: dot/EMA kernels behind nightly feature + intrinsics fallback | ROADMAP-2026 Part 2 curriculum; simd-tokenizer AVX2 evidence (W6) | iai instruction-count wins only (wall-clock explicitly not a gate); fallback oracle-differential |
| K-2 | ds-heap, ds-bitset, ds-map curriculum | ROADMAP.md 28Q1-S1 | per-crate ladder: spec, oracle, property, kani, loom(if lock-free), iai + budget |
| K-3 | algo-stream stat curriculum: bootstrap/test-statistics estimators land beside quantiles | algo-stream 0.2.1 (canonical nearest_rank) | S-8 crates composed; zero duplicated estimators per sweep |
| K-4 | num-linalg expansions for factor math (QR/cholesky for regression/covariance) | num-kit (solve/elimination verified 2026-12-09: kept, -8.2/-13.5/-29.6% instr) | oracle differential vs existing solve; iai deltas recorded |
| K-5 | Kernel optimization loop: clawdius evolve with iai evaluator | clawdius (evaluator pluggable); uring-kit sandbox | champion must win on instruction counts above noise floor; adoption via challenger pipeline (ROADMAP-2026 2.4) |

### R-plane: the research surface

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| R-1 | Research bundle format: dataset hashes + seeds + budgets + report in one estate.data envelope | estate.data; cas-kit; D-5 | a bundle replayed on a clean machine produces byte-identical report |
| R-2 | sheet-engine as the grid surface: factor matrices in, stats out | sheet-engine recalc (incremental 5.2us @10K, deterministic) | formula functions for the stat plane (mean/var/quantile/ols as sheet functions, oracle-differential) |
| R-3 | plychart deterministic render as the chart backend | plychart render (audit 2026: line-tables posture) | same data + theme = byte-identical SVG/PNG |
| R-4 | Report pipeline: markdown tables generated from BudgetReport/estimates | percentile-kit to_markdown; enc-kit docs patterns | report generation property: no hand-transcribed numbers in research docs |

### P-plane: proofs (the workshop's differentiator)

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| P-1 | kani CI in every kit CI (A3 residual) | ROADMAP.md 28Q4-S1 | all L0 quant crates kani-verify on push |
| P-2 | Lean batch: Gauss-Markov, ES subadditivity, VaR monotonicity in alpha, Neumaier exactness | S-9; math-kit-proofs precedent (10/13 axiom-free) | zero sorry; axiom sweep; tier recorded per claim |
| P-3 | loom models for any concurrent quant surface (order-book engine first) | ds-ring/mpmc precedent | model-per-surface inventory (28Q2-S3 carry-over) |
| P-4 | Oracle-forever rule enforcement | num-kit precedent (oracle differential tests kept since adoption) | sweep: every optimized kernel names its oracle; missing oracle = audit finding |

### I/A-plane: infrastructure and the agent loop

| ID | Item | Anchor | Acceptance |
|----|------|--------|------------|
| I-1 | release-kit breadth for every workshop crate | ROADMAP.md 27Q3-S1 | 5 releases with provenance + SBOM |
| I-2 | platform-factory for the runner images the Workshop needs | ROADMAP.md 27Q3-S2 | images via pf, Dockerfiles retired |
| I-3 | shared compile cache | ROADMAP.md 27Q3-S3 | warm-by-default runners (measured delta) |
| I-4 | redundancy sweeps score the Workshop planes quarterly | M-14/O-7 tooling | new duplicate groups become sprint items or registered no-action |
| I-5 | dependency health automation | O-2/O-8 (dep-health-fix.py shipped 2026-12-04) | yank auto-PR + advisory merge |
| A-1 | crawlkit collection loops for Workshop datasets | crawlkit schedule; estate-integration | datasets land content-addressed (D-5), crawl+compare evidence logged |
| A-2 | research replication agent: given a bundle, re-run and diff reports | estate-integration; R-1 | agent reproduces a third-party bundle or reports the exact non-reproduction cause |

---

## Sprint plan

Sprint anatomy and the standing workflow are identical to `docs/ROADMAP.md` (contract,
7-step workflow, blast-radius gates, evidence). This section sequences the inventory above.
Sprints here never accept wall-clock evidence; if a sprint's contract accidentally needs
one, it moves to `docs/ROADMAP.md` and the slot takes the next deterministic item.

### 2027: determinism foundations

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 27Q1-S1 | D-2 replay reproducibility proof on trade-tester | byte-identical receipt dump test green, committed |
| 27Q1-S2 | S-1 OLS/HAC extraction lands | canonical crate published; trade-tester consumes; differential green |
| 27Q1-S3 | D-1 replay format v1 SPEC + enc-kit frames | SPEC.md + roundtrip property + fuzz target |
| 27Q1-S4 | S-4 risk.rs absorbs into algo-stream tier contracts | local quantile copies retired; kani on drawdown invariants |
| 27Q1-S5 | ROADMAP.md 27Q1 deterministic subset: budget files on the 9 kit leaves; dep-health automation | budgets gate; yank auto-PR live |
| 27Q1-S6 | standing loop: sweep + drift + carry-overs | audit page current |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 27Q2-S1 | S-2/S-3 factor + copula + cointegration law harnesses | property suites green, tiers recorded |
| 27Q2-S2 | S-5/S-7 hrp + montecarlo + portfolio determinism contracts | byte-stable outputs proven |
| 27Q2-S3 | D-3 deterministic sharding + merge | property proof green on synthetic corpora |
| 27Q2-S4 | D-4 checkpoint/resume chaos test | kill-at-any-point resumes identical |
| 27Q2-S5 | kit-freeze gate verdict executed (March sweep): if lifted, stat-kit repo decision ADR | ADR written either way |
| 27Q2-S6 | standing loop | clean |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 27Q3-S1 | S-6 blackscholes accuracy tier + budgets | residual property + iai budget |
| 27Q3-S2 | K-4 num-linalg QR/cholesky | differential + iai deltas |
| 27Q3-S3 | B-1 pure-sim separation | kernel has no I/O deps (layer gate) |
| 27Q3-S4 | I-1..I-3 release-kit + platform-factory + sccache (ROADMAP.md carries the workflow) | 5 releases; 5 images; warm runners |
| 27Q3-S5 | R-1 bundle format v1 | envelope spec + replay test |
| 27Q3-S6 | standing loop | clean |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 27Q4-S1 | S-8 stat curriculum crates (bootstrap, tests, robust) | published + composed |
| 27Q4-S2 | B-2 ledger-exact PnL (type-fixed through accounting) | kani penny-safety; no-f64 gate |
| 27Q4-S3 | P-4 oracle-forever sweep | inventory table complete; findings filed |
| 27Q4-S4 | adoption census #1 scoped to Workshop crates | adoption numbers on the audit page |
| 27Q4-S5 | year review + 2028 contracts | evidence columns filled |
| 27Q4-S6 | standing loop | clean |

### 2028: the engine

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 28Q1-S1 | B-3 order-book engine on ds-heap | invariants property-tested; budget written |
| 28Q1-S2 | B-4 strategy traits + B-5 grids/walk-forward | deterministic enumeration property |
| 28Q1-S3 | K-1/K-2 kernel curriculum (algo-simd pilot + ds-heap/bitset/map) | iai wins recorded; ladder complete |
| 28Q1-S4 | R-2 sheet-engine stat functions | oracle-differential vs stat plane |
| 28Q1-S5 | B-6 overfitting guards | null-case rejection rate documented |
| 28Q1-S6 | standing loop | clean |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 28Q2-S1 | B-7 unified scenario runner (EVM/HL/order-book) | one binary, shared receipt schema |
| 28Q2-S2 | S-9 Lean batch #1: Gauss-Markov + ES subadditivity | zero sorry; axiom sweep |
| 28Q2-S3 | R-3 deterministic charts | byte-identical SVG property |
| 28Q2-S4 | D-5/D-6 dataset addressing + ingest leaf | hash-addressed corpora; iai/byte metric |
| 28Q2-S5 | K-5 clawdius iai-evaluator loop first run | champion adopted via challenger pipeline or honest negative recorded |
| 28Q2-S6 | standing loop | clean |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 28Q3-S1..S5 | P-1 kani CI breadth; P-3 loom inventory; R-4 report pipeline; A-1 crawlkit dataset loops; I-4 quarterly sweep | per-item acceptance |
| 28Q3-S6 | standing loop | clean |

| Sprint | Contract | Done when |
|--------|----------|-----------|
| 28Q4-S1..S4 | P-2 Lean batch #2; estate-integration full composition; year review; 2029 contracts | per-item acceptance |
| 28Q4-S5 | standing loop | clean |
| 28Q4-S6 | standing loop | clean |

### 2029: scale (deterministic scale)

Quarter themes, contracts written at quarter start:

| Quarter | Theme | Sprint shape |
|---------|-------|--------------|
| 29Q1 | Distributed deterministic replay | shards + order-independent merge (D-3 at real corpus scale); checksummed shard handoff via cas-kit |
| 29Q2 | Proof coverage census + stat plane proofs #2 | every Workshop crate: tier table complete; copula/cointegration laws to Lean where machine-checkable |
| 29Q3 | Research automation | replication agent (A-2) re-runs every 2027-2028 bundle; non-reproductions fixed at source |
| 29Q4 | Footprint endgame | binary + allocation budgets on every Workshop binary; size regressions gate |

### 2030: automation

| Quarter | Theme | Sprint shape |
|---------|-------|--------------|
| 30Q1 | Kernel evolution at scale | K-5 loop on every hot kernel; champions adopted through the challenger pipeline with iai evidence |
| 30Q2 | Collection plane | crawlkit loops feed D-5 corpora automatically; schema drift alarms |
| 30Q3 | Replication plane | A-2 agent is the standard way research claims are checked; human spot-checks sampled |
| 30Q4 | Footprint + hygiene endgame | audit scorecard: Workshop planes fully green |

### 2031: the Workshop public

| Quarter | Theme | Sprint shape |
|---------|-------|--------------|
| 31Q1 | Public deterministic benchmarks | instruction-count + allocation league tables for stat/backtest kernels, reproducible from CI |
| 31Q2 | Framework publication | the deterministic quant framework documented and published (crates + book) |
| 31Q3 | Proof corpus release | stat/math proofs public; tier honesty documentation |
| 31Q4 | 2031 audit + next roadmap | the 2026-12-09 audit class re-run; delta becomes the next plan |

---

## Interlocks and exclusions

- **Kit freeze**: new statistics/backtest crates land inside existing kit repos until the
  freeze gate (first verdict 2027-03, ROADMAP.md Part 8) records clean sweeps; a new
  `stat-kit`/`backtest-kit` repo requires that verdict plus an ADR.
- **Timing items are not deleted, they are deported**: latency capture, SLO gates, soak
  trials, and allocator RSS verdicts stay on `docs/ROADMAP.md` (27Q2-S2, 27Q2-S4, 29Q3).
  The Workshop consumes their outputs (a percentile budget is a number; the Workshop never
  measures one itself).
- **The challenger pipeline governs all optimization** (ROADMAP-2026 section 2.4): a kernel
  change wins by instruction-count margin above the noise floor, adopts through
  estate-integration, and the loser is deleted, never feature-flagged.
- **Money-paths**: fixed-point or checked arithmetic only (standing rule); B-2 makes it a
  gate, not a preference.
- **Honest negatives are deliverables**: the simd-tokenizer AVX2 rejection is the template;
  any sprint that measures against its bar and loses ships the evidence and stops.
