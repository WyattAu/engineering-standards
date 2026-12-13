# ADR-0027: new kit planes: observability analytics, runtime introspection, security posture

- **Date**: 2026-12-10

Status: proposed 2026-12-10 (owner-directed) · Demarcates against: the quant program
of record (`docs/ROADMAP-QUANT.md`, WS-0..WS-I) and its shipped kits (`tape-kit`,
`analytics-kit`) · Freeze disposition: lifted for exactly the three planes named here;
in force everywhere else.

## Context

A capability audit (2026-12-10) checked the estate's measurement and security kits
against 21 named capabilities. Result: zero kit-level coverage for threshold violation
rate, session/journey latency, heatmaps, queue-vs-processing time, temporal clustering,
SLI/SLO error budgets, bad minutes, goodput, burn rate, allocation rate per unit of
work, live set vs resident set, stall/pause events, unauthenticated entry points,
minimum attack path length, blast radius, privilege escalation surface, and
runtime-reachable vulnerability reachability. The root cause is architectural:

1. percentile-kit's tracker is deliberately time-blind ("windows, not histograms",
   `lib.rs:22`): samples are bare `f64`, no timestamps, no labels. Session, journey,
   heatmap, and windowed-rate analytics are structurally impossible on it, and adding
   them would break its documented lock-free contract.
2. alloc-kit counts allocations but composes nothing (no live-set snapshots, no
   per-unit-of-work rates, no procfs reading).
3. No kit owns a graph over services, credentials, entry points, and data stores; the
   only reachability tool is `check-layers.py` (dependency direction), and security
   reachability (the dalek-D2 analysis) is done as unrecorded manual judgment.
4. metrics-kit's exemplar slots (one per series, last-writer-wins) are the seed of
   session correlation but cannot hold distributions.

Meanwhile the quant program (`docs/ROADMAP-QUANT.md`) already shipped `tape-kit` (OHLCV
tape format, fixed-point prices) and `analytics-kit` (portfolio analytics: drawdown,
HHI; factor regression lands as packages A-03..A-12). The owner directed that new
capability planes be founded as new kits with correct layer dependencies rather than
overloading existing ones.

## Decision

Found three kit repos. Demarcation first: the statistics canon, backtest/simulation
engine, and OHLCV data spine are **owned by the quant program** (analytics-kit,
tape-kit, the WS-B/WS-C/WS-E packages, plycompute absorption); this ADR claims only
the planes the quant program does not cover. Existing kits are never consumers of new
kits; dependency direction is one-way (new depends on old), enforced by
`check-layers.py` from day one via `estate-tiers.json` registration.

### 1. `obs-kit`: observability analytics plane (L1)

Timestamped samples and the analytics that run over recorded windows. Distinct from
`analytics-kit` (portfolio math): obs-kit answers "what happened to latency/work over
time"; analytics-kit answers "what is the portfolio's risk". Emits records; never
stores long-term (the time-series backplane, benchmark-hub + VictoriaMetrics per
ROADMAP.md M-12, is infrastructure, not a kit).

| Crate | Layer | Concern | Depends on |
|-------|-------|---------|------------|
| `obs-sample` | L1 | timestamped sample records (value + ns + optional labels/session id), fixed-capacity ring views | ds-kit (`ds-ring`), percentile-kit (`nearest_rank`) |
| `obs-window` | L1 | time-bucket aggregation: violation-rate counters, bad-minute marks, time-x-latency heatmap buckets, temporal-clustering preprocessing | `obs-sample` |
| `obs-slo` | L1 | SLI/SLO bookkeeping: error-budget state, burn rate, goodput over recorded windows | `obs-window` |
| `obs-journey` | L1 | session + journey spans; queue-time vs processing-time dual timestamps | `obs-sample`, `obs-window` |

### 2. `rt-kit`: runtime introspection plane

| Crate | Layer | Concern | Depends on |
|-------|-------|---------|------------|
| `rt-counters` | L0 | stall/pause/quiesce EVENT counters (counts only; durations are time-gated and live in the infra plane) | nothing |
| `rt-alloc` | L1 | allocations-per-op helpers, live-set snapshot types composed with alloc-kit counters | alloc-kit |
| `rt-proc` | L2 | procfs readers (RSS, CPU); the eventbusd mem-harness graduates here; time-windowed consumption stays on the ROADMAP.md track | nothing from kits |

### 3. `sec-kit`: static security posture plane (deterministic)

Dynamic perimeter work stays with penthera (external); `sec-inventory` ingests its
reports as inputs, it does not replace it.

| Crate | Layer | Concern | Depends on |
|-------|-------|---------|------------|
| `sec-graph` | L0 | attack-path graph over CSR (math-graph pattern): minimum attack path length, blast radius (reverse reachability), privilege-escalation surface from policy matrices | math-kit (`math-graph`) |
| `sec-inventory` | L1 | entry-point + route inventory; unauthenticated-entry detection matrix; penthera report ingestion | `sec-graph` |
| `sec-reach` | L1 | advisory-to-surface reachability decision records (formalizes the dalek-D2 manual analysis); one gate-able record per finding | `sec-graph` |

### Demarcation (what this ADR does NOT found, and who owns it)

| Concern | Owner | Note |
|---------|-------|------|
| OHLCV/event tape format | `tape-kit` (shipped) | WS-0 data spine; fixed-point prices, monotonic ms timestamps |
| Portfolio analytics (drawdown, HHI, factor regression, frontier, attribution) | `analytics-kit` (shipped + A-03..A-12) | plycompute surfaces absorb progressively per the survey rules |
| OLS/HAC regression engine | WS-C / analytics-kit A-03.. | extracted from trade-tester sim-harness; coordinate to avoid a second regression crate |
| Backtest/simulation engine | WS-E trade-tester ladder + plycompute `backtest.rs` | pure-sim separation (ROADMAP-QUANT B-1) lands inside the ladder, not a new repo |
| Research bundle reproducibility | WS-G studies flywheel + estate.data envelope | bundle = envelope convention; cas-kit addressing |
| Neural policy / distillation | WS-F latent-oracle | out of scope here |

## Freeze disposition

The kit freeze (ROADMAP-2026 Part 8) is lifted for exactly these three planes, with its
spirit preserved as conditions instead of prohibition:

- each new crate registers CONSUMERS and enters estate-integration composition at
  publish time;
- adoption telemetry (O-4 extension) reports per-crate adoption on the audit page from
  the first quarter after publish;
- any new crate with zero consumers two quarters after publish becomes a retirement
  candidate in the quarterly sweep;
- the freeze remains fully in force for any plane not named in this ADR (statistics
  canon beyond analytics-kit's scope, backtest repos, and others require their own
  ADR against a measured demand).

## Consequences

- `estate-tiers.json` gains layer entries for every crate above; `check-layers.py`
  enforces direction from day one (obs/rt/sec depend on existing kits; the reverse is
  a gate failure).
- estate-integration gains a composition test per plane as crates publish.
- The capability audit's cluster A/B items map: obs-kit carries violation rate, bad
  minutes, heatmaps, burn rate (over recorded windows), session/journey, queue-vs-
  processing; rt-kit carries allocs-per-op, live-set, stall counters; CPU-overhead
  percentage and time-windowed availability queries are infrastructure-plane work
  (benchmark-hub + VictoriaMetrics per ROADMAP.md M-12/29Q3), not kit features.
- sec-kit closes the security-posture cluster for the static, deterministic half;
  runtime-reachable vulnerability tooling remains open (flagged, needs call-graph or
  eBPF investment).
- Sequencing anchor: first crates land as 2027 Q2-Q3 sprints per ROADMAP.md; obs-kit
  obsoletes nothing existing (percentile-kit keeps its time-blind tracker as the L0/L1
  hot-path sampler; obs-sample composes it with timestamps).

## Amendment (2026-12-13): obs-sample layer reconciled to L2

The layer table above assigns `obs-sample` L1. In practice it composes
`percentile-kit`, which `estate-tiers.json` registers L2, and the layer rule
forbids L1 depending on L2. The registry (docs/layers.md) is authoritative,
so `obs-sample` is L2: registered in `estate-tiers.json`, declared in its
Cargo.toml metadata, and documented in its REQUIREMENTS.md. The original
assignment stays visible above per the supersession rule.
