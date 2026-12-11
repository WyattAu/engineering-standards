Status: ACTIVE (quant)
# Quant Workshop Roadmap - the complete work inventory

Companion to `ROADMAP-2027-2031.md` (which is calendar-gated). This
roadmap is **dependency-gated only**: every work package here can start
the moment its prerequisites are DONE, in any order, at any time. No
time gates exist in this document - no dates, no quarters, no external
calendars. Blocks are units of capacity, consumed as available.

Adopted 2026-12-10. Roadmap of record for the quant program; pair with
the estate ledger and `estate-ml-experiments` discipline for every
training run.

## Purpose

Build a **massive quant workshop at scale**: a unified data spine, a
bit-exact numeric core, a research engine (backtest + replay + shadow),
a widget factory that publishes analytics to the estate, and two
research ladders (on-chain execution; searchless neural policy) - all
dogfooding the crate fleet, all reproducible, all measured.

## The scale ladder (what "at scale" means, measurably)

| Scale | Exit criteria (all required) |
|---|---|
| **Scale 1 - Spine** | One tape format serves ETF OHLCV, Hyperliquid, and Lichess-derived data; every dataset carries an estate.data envelope; the numeric-correctness standard is written and enforced by fixtures |
| **Scale 2 - Factory** | 20 analytics widgets live (ETF_QUANT_PLAN ranks 1-20); each widget = WASM crate + docs + golden numeric fixtures; trade-tester M3 acceptance met |
| **Scale 3 - Engine** | trade-tester M4 shadow daemon live; M5 60-day shadow gate passed or in progress; latent-oracle M2+ (distillation scale-up) under SPRT; ≥6 quant studies published |
| **Scale 4 - Industrial** | Replay infra replays any historical window end-to-end (ETF + on-chain); widget factory produces a new widget from template in <1 day; quant crate family published and documented |

Scales stack: each requires the previous. Work packages below are
tagged with the scale they serve.

---

## WS-0 - Data spine (Scale 1)

Everything reads from one place, in one format, with provenance.

| ID | Package | DONE criteria | Depends |
|----|---------|---------------|---------|
| D-01 | **Tape format spec** - one binary/JSONL format for OHLCV + trade ticks + derived series; estate.data envelope (`kind: quant.tape.v1`); versioning + migration note | spec doc + reader/writer crate + round-trip test | - |
| D-02 | **ETF OHLCV ingestion** - Yahoo daily/intraday into tapes for the 89-ETF universe; incremental updates; gap detection | 89 tapes with ≥5y daily; ingestion idempotent; gap report clean | D-01 |
| D-03 | **Hyperliquid tape import** - wire `hl-data` (trade-tester crate) output into the tape format | HL capture windows replayable through the same reader | D-01 |
| D-04 | **Factor + macro data registry** - Fama-French daily factors (Dartmouth ZIP), FRED 3M T-bill; keyed, versioned, provenance-stamped | registry API returns aligned factor/rate series for any ETF window | D-01 |
| D-05 | **Lichess PGN pipeline** - `latent-oracle-data` outputs tape-compatible position/label shards | shard manifest + counts; reproducible from raw dump | D-01 |
| D-06 | **/fast data lifecycle** - storage layout, retention policy, checksums; crash-recovery note (the volume already hosts trade-tester captures) | lifecycle doc + checksum sweep tool + restore drill passed | D-01 |
| D-07 | **Dataset catalog** - every dataset discoverable (name, span, provenance, envelope kind); feeds the apex /data page | catalog page live + estate-audit aware | D-01..D-05 |

## WS-B - Numeric correctness core (Scale 1)

The trade-tester standard - bit-exact differential validation against
a reference - generalized to every quant computation. Estate law:
fixed-point or checked arithmetic on money-paths; no silent overflow.

| ID | Package | DONE criteria | Depends |
|----|---------|---------------|---------|
| N-01 | **Numeric standard doc** - representation policy per domain (prices: integer-scaled; returns: f64 with documented tolerance; AMM: bit-exact u256), overflow policy, rounding policy | doc + review against trade-tester MATH-SPEC conventions | - |
| N-02 | **Golden fixture harness** - the differential-testbed pattern (trade-tester M0) as a reusable crate: record reference outputs, replay, report conformance % | crate + used by ≥1 consumer (W-01) | N-01 |
| N-03 | **Property-test suite** - overflow/rounding property tests for every analytics function (WS-C) | suite wired into CI gate tier for quant crates | N-02 |
| N-04 | **Lean boundary proofs** (optional, mirrors THM-7/8/9): integer-bound theorems for any new money-path math | only where a strategy-adjacent theorem warrants it; zero sorries | N-01 |

## WS-C - Analytics core (Scale 2)

The math behind the widgets, one crate package each. Every package:
golden fixtures (N-02), property tests (N-03), docs, benches.

| ID | Package (from ETF_QUANT_PLAN) | DONE criteria | Depends |
|----|-------------------------------|---------------|---------|
| A-01 | `drawdown.rs` - underwater curve, recovery periods, max-DD duration | fixtures vs reference impl; bench | N-02 |
| A-02 | `concentration.rs` - HHI holdings + sector, DOJ threshold overlay | fixtures; DOJ threshold unit tests | N-02 |
| A-03 | `factor.rs` - Fama-French 3-factor regression (Mkt-RF, SMB, HML) | regression vs reference on sample window | D-04, N-02 |
| A-04 | `rolling.rs` - rolling beta/TE/IR with windowed stats | fixtures + bench | N-02 |
| A-05 | `tail.rs` - Cornish-Fisher skew-adjusted VaR | fixtures vs published examples | N-03 |
| A-06 | `omega.rs` - omega ratio surface across thresholds | fixtures | N-03 |
| A-07 | `stylebox.rs` - 3×3 style box from factor loadings | fixtures | A-03 |
| A-08 | `stress.rs` - historical shock replay (2008/COVID/2022) | scenario specs + fixtures | D-02 |
| A-09 | `attribution.rs` - Brinson allocation vs selection | fixtures vs worked example | A-03 |
| A-10 | `efficient-frontier.rs` - Markowitz + tangency with risk-free | fixtures | D-04 |
| A-11 | `overlap.rs` - Jaccard + weighted holdings overlap matrix | fixtures on 89-ETF universe | D-02 |
| A-12 | `momentum.rs` - sector rotation relative strength | fixtures | D-02 |

## WS-D - Widget factory (Scale 2)

Each widget = WS-C math (or existing WASM) + Solid component + docs +
a study note. Ordered by the plan's composite rank; "reuse" widgets
ship first (lowest risk, closes ranks fast).

| ID | Widget (rank) | Base | DONE criteria |
|----|---------------|------|---------------|
| W-01 | Holdings Treemap (1) | reuse existing | live on /etf; fixture-passing |
| W-02 | VaR/CVaR (14) | reuse quant_var | portfolio-scoped, live |
| W-03 | Monte Carlo Projection (16) | reuse quant_montecarlo | ETF-prices mode live |
| W-04 | Drawdown Analysis (5) | A-01 | live + study note |
| W-05 | Concentration HHI (8) | A-02 | live + study note |
| W-06 | Risk-Return Scatter (7) | client JS | live |
| W-07 | Efficient Frontier (6) | A-10 | live |
| W-08 | Sector Radar (3) | client JS | live |
| W-09 | Factor Exposure Regression (2) | A-03 + D-04 | live + study |
| W-10 | Holdings Overlap Matrix (4) | A-11 | live |
| W-11 | Stress Test Scenarios (9) | A-08 | live |
| W-12 | Performance Attribution (10) | A-09 | live + study |
| W-13 | Rolling Beta Heatmap (11) | A-04 | live |
| W-14 | Tracking Error (12) | A-04 | live |
| W-15 | Style Box (13) | A-07 | live |
| W-16 | Sector Rotation Momentum (17) | A-12 | live |
| W-17 | Tail Risk Cornish-Fisher (18) | A-05 | live |
| W-18 | Omega Ratio Surface (19) | A-06 | live |
| W-19 | Information Ratio TS (20) | A-04 | live |
| W-20 | Correlation Network (15) | existing | live |

DONE for each: WASM wired, docs section, numeric fixtures green,
estate-audit PASS, entry in the /etf widget index.

## WS-E - trade-tester execution ladder (Scale 2 → 3)

The spec → Lean → execution ladder continues exactly as designed.
PRIVATE repo; strategy-adjacent material stays in-repo.

| ID | Package | DONE criteria | Depends |
|----|---------|---------------|---------|
| E-01 | **M3 completion** - full-day byte-match replay acceptance (revm fork backend, AlloyDB sync-over-provider at v43) | acceptance replay PASS; triaged 5% edge closed or spec-decided | M1/M2 (done) |
| E-02 | **hl-data → tape bridge** - HL captures into D-01 tapes | replay driver reads tapes | D-01, D-03 |
| E-03 | **M4 shadow-mode daemon** - dogfoods clock-kit, uring-kit, telemetry, ledger-kit | daemon live in shadow mode; metrics exported | E-01 |
| E-04 | **M5 60-day shadow gate + kill-criteria review** | gate report written per SPEC; go/no-go recorded | E-03 + 60 days of shadow uptime |
| E-05 | **M6 execution contract + per-chain submission** | contract spec + implementation, gated on M5 pass | E-04 |
| E-06 | **amm-core public split** - the uring-kit extraction pattern: MATH-SPEC + amm-core to a standalone public repo | public repo live, docs, crates.io publish | E-01 |

## WS-F - latent-oracle research ladder (Scale 2 → 3)

Strictly 0-ply searchless policy; SPRT-gated; small-budget frontier
mapping. Every run follows estate-ml-experiments discipline (name,
config-first, seeds, baselines, champion tracking, crash handling).

| ID | Package | DONE criteria | Depends |
|----|---------|---------------|---------|
| F-01 | **S-series formalization** - the S5/S11 runs (parity, w8_bounded, w8_concat, w8q6, w8_tclip, calfix, yreg) documented as experiments with configs, seeds, results, and conclusions in the experiment ledger | ledger complete; conclusions one-line each | - |
| F-02 | **Distillation scale-up** - next budget step on the parameters/label-quality curve; SPRT-gated | SPRT run complete vs SF16 baseline; result on the research map | D-05 |
| F-03 | **Quantization ladder** - w8 variants formalized into a systematic quantization study (the S11 family generalized) | study published with the ladder table | F-01 |
| F-04 | **Symbolic invariants expansion** - O(1) invariants beyond legality/repetition (dead-position classes) | invariant suite + Elo delta measured | F-02 |
| F-05 | **Training infra on runner01** - training runs offloaded to the always-on VM (or declared infeasible with measurements) | either runs live remotely or a measured no-go doc | infra |

## WS-G - Research studies flywheel (Scale 2 → 3)

The insights pattern (ETF allocation study, G1 storm report) applied
to quant. Each study = Dataset + Article schema, committed data,
reproducible numbers.

| ID | Study | DONE criteria |
|----|-------|---------------|
| G-01 | Sector concentration in the 89-ETF universe (HHI distribution over time) | published + Dataset schema |
| G-02 | Drawdown anatomy: recovery-time distribution across asset classes | published + Dataset |
| G-03 | Factor exposure of "core" ETFs - how much is really just market beta? | published + Dataset |
| G-04 | Tracking-error league table | published + Dataset |
| G-05 | The AMM math series (public-safe trade-tester material): bit-exactness as an engineering discipline | published post E-06 |
| G-06+ | Ongoing: one study per widget batch (W-xx studies count here) | rolling |

## WS-H - Infrastructure (continuous)

| ID | Package | DONE criteria |
|----|---------|---------------|
| H-01 | **Backtest compute offload** - hosting01/runner01 executes replay/train batches (env intact, 32 threads; memory-check rule enforced) | offload runbook + one real batch executed remotely |
| H-02 | **Data retention + integrity sweep** - scheduled checksum/capacity audit on /fast | cron + first audit report |
| H-03 | **Quant CI tier** - quant crates get the estate CI gate tier with N-03 property tests in the loop | gate wired, PASS |
| H-04 | **GPU decision gate** - measure whether latent-oracle scale-ups warrant GPU rental (ito-compute) or stay small-budget CPU | measured decision doc |

## WS-I - Publication and standards (continuous)

| ID | Package | DONE criteria |
|----|---------|---------------|
| I-01 | **Quant crate publishes** - analytics crates to crates.io per WF-5 (estate-audit PASS required) | family published + documented |
| I-02 | **MATH-SPEC conventions propagated** - the spec→proof→execution ladder documented as a canon workflow for any strategy-adjacent math | runbook in engineering-standards |
| I-03 | **Estate integration** - quant crates consumed by estate-integration (the dogfooding suite) | consumers wired + audit clean |

---

## Dependency DAG (summary)

```
D-01 tape format ──┬─ D-02 ETF tapes ──┬─ A-01..A-12 ── W-01..W-20 ── G-xx studies
                   ├─ D-03 HL import ──┤                    │
                   ├─ D-04 factors ────┘                    │
                   ├─ D-05 Lichess ──── F-02 distillation ──┤
                   └─ D-06/07 lifecycle/catalog             │
N-01 standard ── N-02 fixtures ── N-03 property tests ───────┘ (gates every A-xx)
E-01 M3 (done deps) ── E-03 shadow ── E-04 gate ── E-05 execution
E-06 amm-core split (after E-01) ── G-05 study
H-01..H-04 continuous; I-01..I-03 per family
```

## Capacity blocks (how work is consumed)

A **block** is a focused unit consumed whenever capacity exists -
evenings, weekends, offload windows. Blocks have no dates; they enter
when prerequisites are DONE and exit when DONE criteria are met.

| Block type | Contains | Typical size |
|---|---|---|
| B-data | one D-xx package | 1-3 sessions |
| B-core | one A-xx package (math + fixtures + bench) | 1-2 sessions |
| B-widget | one W-xx (wire + docs + study note) | 1 session |
| B-replay | E-01 slices (one replay window per block) | 1-2 sessions |
| B-shadow | E-03 slices | 2-4 sessions |
| B-train | one F-xx run + ledger entry | 1-3 sessions |
| B-study | one G-xx | 1 session |
| B-infra | one H-xx/I-xx | 0.5-1 session |

Rule: at most one B-replay or B-train in flight at a time (both are
long-running and machine-heavy); everything else parallelizes freely.

## Risk register (quant-specific)

| Risk | Mitigation |
|---|---|
| Numeric silent overflow on money-paths | N-01 policy + N-03 property tests + trade-tester bit-exact exemplar |
| Reference-impl drift in fixtures | N-02 harness records reference provenance + version |
| Exchange/API data gaps | D-02 gap detection + D-06 integrity sweep |
| DDG/Google API rate limits | split/throttled rank checks (already hit once) |
| Strategy leakage (trade-tester is PRIVATE) | E-06 split pattern; public-safe spec split from strategy spec |
| GPU absence for scale-ups | F-05 measured decision before committing to large runs |
| Workstation memory pressure | starlight-sites CI-only rule applies to heavy builds; offload via H-01 |
| Scope creep into product features | widget list is frozen at rank 1-20 until Scale 2 exits |

## Pairs with the main roadmap

ROADMAP-2027-2031.md carries the calendar-gated program (GSC pulls,
triage sessions, flywheel cadence, quarterly reviews). Where the two
touch, the quant roadmap is dependency-gated and the main roadmap's
quant items cross-reference work packages by ID. Publication spikes
(I-01, G-xx) align naturally with the main roadmap's quarterly
publish waves - by dependency, not by date.
