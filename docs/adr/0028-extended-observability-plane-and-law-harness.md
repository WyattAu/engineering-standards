# ADR-0028: extended observability plane: queueing decomposition, microarchitecture counters, memory forensics, SLO formalism, and the observability law harness

Status: proposed 2026-12-10 · Extends: ADR-0027 (adds crates to `rt-kit`, `obs-kit`,
`stat-kit`; founds no new repos) · Origin: capability audit round 2, 2026-12-10 (45
named capabilities; zero existing kit coverage; verified by source sweep).

## Context

ADR-0027 founded `obs-kit`, `rt-kit`, `sec-kit`. A second capability round named 45
deeper observability requirements. They decompose into six families, each with a
deterministic core that slots into the ADR-0027 architecture as one new crate or a
crate extension, plus a time-gated feed boundary that stays in the infrastructure
plane:

- **F1 queueing/decomposition** (service vs wait, TTFB vs TTLB, lock wait vs hold,
  runqueue latency, critical path vs self time, incident decomposition)
- **F2 distribution shape and load curves** (tail-to-median, jitter/MAD, modality,
  heavy-tailedness, temporal autocorrelation, coordinated-omission correction, USL
  coefficients, knee proximity, amplification factors, skew/imbalance)
- **F3 microarchitecture and kernel counters** (IPC, TMAM topdown, LLC/TLB misses,
  context switches, cgroup throttling, PSI, spatial locality/false sharing)
- **F4 memory forensics** (RSS/PSS/USS, major vs minor faults, working set, allocation
  churn, infant mortality and promotion, fragmentation ratio, sawtooth vs staircase,
  reclaimability)
- **F5 SRE budget formalism** (multi-window multi-burn-rate conditions, user-weighted
  vs request-weighted SLIs, bad minutes with minimum volume gates, composite dependency
  ceiling, SLI coverage ratio, promotion)
- **F6 the laws of the analytics themselves** (zero denominator resilience,
  additivity/aggregatability, scale invariance, distributional honesty, causal
  isolation, graceful degradation fidelity, user impact coupling)

F6 is not a metric family. It is the property contract that every F1-F5 crate must
satisfy: ADR-0026's law-first contract applied to the observability plane. Shipping
these numbers without their laws is what the estate does not do.

## Decision

### 1. `rt-kit` gains `rt-perf` (L2): kernel and microarchitecture counter readers

Monotonic counter reads with deterministic deltas. No kit dependencies (procfs, cgroupfs,
`perf_event_open` syscalls are OS interfaces, not estate code).

| Counter family | Source | Feeds |
|----------------|--------|-------|
| PSI (cpu/memory/io some/full stalls) | `/proc/pressure/*` | F3 stall analytics |
| cgroup CPU throttling (nr_throttled, throttled_usec) | cgroupfs | F3 |
| context switches (voluntary/involuntary) | `/proc/<pid>/status` | F3 |
| major vs minor page faults | `/proc/<pid>/stat` min_flt/maj_flt | F4 |
| RSS / PSS / USS | `/proc/<pid>/status` + `smaps_rollup` | F4 |
| reclaimability (page pools) | `/proc/vmstat` | F4 |
| IPC, TMAM level-1 topdown (retiring/bad-spec/frontend/backend bound), LLC and TLB miss rates | `perf_event_open` fixed + general counters | F3 |

TMAM note: the level-1 topdown classification is deterministic arithmetic over four
counter deltas; no vendor tooling required. LLC/TLB rates are computed per instruction
retired (deterministic ratio). Level-2+ breakdown is out of scope.

### 2. `obs-kit` gains `obs-queue` (L1): queueing decomposition

| Concern | Detail |
|---------|--------|
| triple-timestamp decomposition | enqueue / service-start / done per message: queue wait vs service time split, derived from obs-journey's dual-timestamp pattern |
| TTFB vs TTLB | first-byte and last-byte write markers per request |
| coordinated-omission correction | deterministic correction over a demand record (intended send schedule vs actual responses); the open-loop load capture feeding it is infrastructure, not kit |
| critical path vs self time | report view over iai-callgrind self/inclusive call costs: deterministic call-graph attribution, no wall clock |

### 3. `rt-alloc` extensions (memory forensics, all deterministic counters)

| Concern | Detail |
|---------|--------|
| allocation cohorts | size-class x age histograms: infant mortality (allocations dying within N ops) and promotion (survivors per budget cycle); a TrackingAllocator extension (dhat covers half; cohorts are the missing half) |
| churn | allocations + frees per work unit (alloc-kit counters over named work units) |
| fragmentation ratio | allocator-specific stat backends (mimalloc stats, glibc `malloc_info`) behind a small trait |
| sawtooth vs staircase | deterministic trajectory classifier over recorded RSS series (rt-proc feed) |

### 4. `obs-slo` extensions (SRE budget formalism, deterministic policy math)

| Concern | Detail |
|---------|--------|
| multi-window multi-burn-rate conditions | paired fast/slow windows with threshold pairs (Google SRE alerting policy) evaluated over recorded windows |
| user-weighted vs request-weighted SLIs | weighting policy in aggregation; both computed, never mixed silently |
| bad minutes with minimum volume gates | per-minute buckets + min-volume predicate before a minute can be bad |
| composite dependency ceiling | system SLO ceiling composed from dependency SLAs (min/composition algebra) |
| SLI coverage ratio | journey registry x SLI registry inventory math |

### 5. `stat-kit` curriculum additions

| Crate | Adds | Notes |
|-------|------|-------|
| `stat-shape` | modality (dip test/mode counting), heavy-tail index (Hill), MAD/jitter | deterministic over recorded samples |
| `stat-usl` | USL alpha/beta/gamma fitting, knee detection, proximity-to-knee, amplification factors | nonlinear regression over recorded load curves; inputs are infrastructure-measured, the math is deterministic |
| `stat-series` (extend) | temporal autocorrelation (lag-k) | feeds temporal clustering |
| `stat-test` (extend) | survival analysis over recorded durations | recorded durations only |

### 6. The observability law harness (binds every crate above)

Nine laws, each with its proof tier. A crate in this plane that violates a law does not
ship, exactly as math-kit does not ship an abstraction whose laws it cannot state.

| Law | Statement (shape) | Tier |
|-----|-------------------|------|
| L-1 zero denominator resilience | every ratio site returns a defined, documented value (or a marked NotGated) when its denominator is zero | proptest over degenerate inputs; kani on division sites |
| L-2 additivity / aggregatability | shard + order-independent merge = monolithic for every statistic | property test; generalizes the D-3 merge proof |
| L-3 scale invariance | unit changes (ms to ns, x N scaling) preserve ordering, ratios, and pass/fail verdicts | property test |
| L-4 distributional honesty | every read carries its sample-count tier; reads below the disclosure threshold are marked, never silently presented | construction + gate (generalizes percentile-kit's >=10k rule) |
| L-5 causal isolation | toggling dependency X under fixed seed leaves unaffected outputs byte-identical | differential property test |
| L-6 graceful degradation fidelity | under injected dependency loss, outputs follow the documented degraded path and nothing else | fault-injection property suite |
| L-7 user impact coupling | every SLI names the user journey it proxies; orphan SLIs fail the registry gate | inventory gate |
| L-8 queue-vs-processing separation | wait and service are measured at distinct marked boundaries and never merged into one number without disclosure | construction |
| L-9 counter delta integrity | every counter-derived rate is a delta over monotonic counters with documented wrap/restart behavior | kani/property on delta math |

## Time-gated feed boundary (unchanged)

Durations over live traffic, rates over live windows, CPU percentages, burn-rate
*values in production*, and load generation are infrastructure-plane work
(benchmark-hub, VictoriaMetrics, the service template per ROADMAP.md 27Q2/29Q3). The
kits produce, shape, correct, and law-check the records; infra stores and queries them.
The one deliberate exception carried from W7: `rt-proc` reads `/proc` counters, whose
deltas are monotonic-counter evidence, not wall-clock claims.

## Flagged, not built

- working set size (needs PEBS/re-fault sampling investment)
- runtime false sharing (needs perf c2c; the static CachePadded discipline lint is the
  deterministic half and is a normal gate)
- runtime-reachable vulnerability tooling (needs call-graph or eBPF investment)
- promotion/canary gates (needs a progressive-delivery plane decision first)

## Consequences

- `estate-tiers.json` gains `rt-perf` (L2); `obs-queue`, `rt-alloc` extensions,
  `obs-slo` extensions, `stat-shape`/`stat-usl` inherit their parents' layers.
- The nine laws become REQUIREMENTS.md sections in every observability-plane crate,
  with their tier recorded (the math-kit pattern).
- Scheduling anchor: `rt-perf` and the law harness land as 2027 Q3+ sprints;
  `obs-queue` follows obs-journey; stat additions follow the stat-kit founding.
- Sequencing lives in `docs/ROADMAP-QUANT.md` (WS-blocks) and `docs/ROADMAP.md`;
  this ADR adds crates, not calendar.
