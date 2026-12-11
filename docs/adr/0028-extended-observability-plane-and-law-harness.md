# ADR-0028: extended observability plane: queueing decomposition, microarchitecture counters, memory forensics, SLO formalism, and the observability law harness

- **Date**: 2026-12-10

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

## Amendment (2026-12-10): round-3 capability families and the estimator catalog

A third capability round named 55 further requirements (Kingman VUT decomposition,
bufferbloat, flow-control stall duration, batching linger latency, clock uncertainty
bound, commit wait time, trace variance attribution, right censoring, stationarity vs
drift vs periodicity, effective clock frequency ratio, MPKI, softirq and interrupt
saturation, futex contention, Amdahl serial fraction, speculative and aborted work
ratio, disk await vs hardware service time, metastability/hysteresis/non-recovery,
work-conserving vs head-of-line, kernel reclaim efficiency, slab and unaccounted
memory, swap bandwidth vs occupancy, GC safe-point and barrier tax, cacheline
utilization, NUMA remote ratio, miss ratio curve, memory elasticity, Wilson score CI,
error concentration, expected shortfall and CVaR of outages, burn-rate acceleration,
telemetry drop, sampling completeness, marginal cost per nine, common-cause failure
correlation, Goodhart resistance, Simpson's paradox guard, survivorship bias, observer
effect, denominator coupling). Verdict: zero exist; every one maps to an existing
extension slot below. No new repos, no new ADRs per capability.

### Family mapping (round 3)

| Slot | Absorbs | Evidence class |
|------|---------|----------------|
| `obs-queue` | Kingman VUT decomposition (validity-bounded: rho < 1, moderate variability; the approximation states its own applicability), bufferbloat ratio (queue occupancy vs bandwidth-delay product), batching linger latency (linger-vs-fill timestamps), commit wait (event counts; durations gated), trace variance attribution (per-span variance decomposition), TTFB/TTLB (already covered) | recorded-data math |
| `rt-proc` / `rt-perf` | runqueue scheduling latency (schedstat), softirq/interrupt saturation (`/proc/{softirqs,interrupts}`), disk await vs hardware service time (iostat counters), effective clock frequency ratio (cpufreq/tsc), MPKI (misses per kilo-instruction: generalizes the LLC/TLB rates), kernel reclaim efficiency + swap bandwidth vs occupancy (`vmstat`), slab and unaccounted memory (`slabinfo` + RSS minus sum-PSS arithmetic), NUMA remote access ratio (node counters), futex contention (tracepoint counters), clock uncertainty bound (timex/chrony sources) | monotonic counter reads |
| `rt-alloc` | allocation churn, cohorts, fragmentation (already covered, round 2) | counters |
| `stat-kit` (`stat-shape`, `stat-usl`, `stat-test`) | stationarity vs drift vs periodicity classifier, right censoring (Kaplan-Meier over window-truncated samples: the W7 RSS harness data is right-censored), Amdahl serial fraction (USL special case, beta = 0), Wilson score CI on SLIs (pairs with bad-minute minimum-volume gates), error concentration (reuses analytics-kit HHI), expected shortfall / CVaR of outage losses (stat-risk generalization: ES over recorded outage-loss distributions), burn-rate acceleration (d(burn)/dt over recorded burn series), marginal cost per nine (marginal analysis over a recorded cost(nines) curve) | recorded-data math |
| `obs-slo` | metastability (state oscillation detection), hysteresis (dual-threshold enter/exit transitions), non-recovery (absorbing-state detection), work-conserving vs head-of-line policy verification | property laws over the scheduler state machine |
| `sec-graph` | common-cause failure correlation (shared-dependency reverse reachability IS the correlated failure domain), amplification factors (structural fan-out) | graph math |
| `speculative & aborted work ratio` | domain counters at the consumer (trade-tester aborted-tx ratio; eventbus task aborts) | counter reads |
| GC safe-point time / barrier tax | **N/A today**: the estate has no GC surfaces in production code (Rust + non-GC WASM); the counter design is documented here and reserved for a GC'd runtime adoption | reserved |

### Meta-laws L-10..L-13: measurement-validity laws (round 3 addition)

These govern the *validity of the measurement itself*, not just the value. They join
L-1..L-9 as requirements on every observability-plane crate.

| Law | Statement (shape) | Tier |
|-----|-------------------|------|
| L-10 observer effect bound | every instrumentation path carries a recorded instruction-count overhead bound (iai of instrumented vs uninstrumented); a measurement states its overhead bound alongside its value | construction + iai |
| L-11 Simpson guard | aggregated effects are reported next to segmented effects; a sign reversal between the aggregate and any segment is surfaced, never averaged away | property detector over recorded telemetry |
| L-12 survivorship and denominator reconciliation | every failure/latency denominator reconciles against the population registry; dead and exited units are counted, so survivorship-biased metrics fail the gate (denominator coupling is this law's failure mode) | inventory gate + property |
| L-13 Goodhart resistance | a metric ships only with a deterministic adversarial search showing that gaming the metric degrades the true objective, or a recorded argument why gaming is structurally impossible | adversarial property search |

### The estimator-catalog registry pattern

New capabilities are instances of five registered families, added by PR to the owning
kit's SPEC capability catalog, never by ADR:

| Family | Kit home | Form |
|--------|----------|------|
| counter-reader | `rt-perf` / `rt-proc` | monotonic counter source + delta |
| windowed-aggregator | `obs-window` | bucketing/marking over recorded samples |
| estimator | `stat-kit` | deterministic function over recorded data, oracle + property + tier |
| policy-evaluator | `obs-slo` | threshold/state-machine evaluation over recorded windows |
| law | this ADR's harness | property/kani/Lean requirement binding all of the above |

ADRs are required only for: a new LAW, a new PLANE (kit repo), or a change that
weakens an existing gate. Everything else in this space is catalog work.

## Amendment (2026-12-10): round 4, laws L-14..L-16, and the capability catalog

Round-4 capabilities (EVT via Pickands-Balkema-de Haan, min-plus network calculus,
Allan variance/PSD, Wasserstein-1 canary gates, saddle-node bifurcation distance,
Bode waterbed in autoscalers, Halfin-Whitt heavy traffic, Hurst/LRD, Che stack-distance
approximation, information-theoretic heap diagnostics, percolation fragmentation,
packing efficiency, coherent risk measures, PASTA failure weighting, RSS/PSS/USS,
PSI, slab/unaccounted, swap bandwidth-vs-occupancy, MPKI, softirq saturation, cacheline
utilization, NUMA remote ratio, miss ratio curves, allocation cohorts, fragmentation
as percolation, packing, elasticity, reclaimability) are registered as catalog entries
T-1..T-20, Q-1..Q-13, W-1..W-16, P-1..P-28, X-1..X-6 in
`docs/catalog/observability-quant-catalog.md` (the estimator-catalog source of truth;
kit SPECs are projections of it).

Three new laws join the harness:

- **L-14 risk measure coherence**: risk estimators satisfy the coherence axioms
  (monotonicity, subadditivity, positive homogeneity, translational invariance) or
  disclose non-coherence (VaR is disclosed non-coherent; ES is coherent).
- **L-15 arrival-regime disclosure (PASTA validity)**: SLIs over non-Poisson arrival
  regimes are weighted by arrival intensity and disclose the regime; time-average and
  arrival-average are never silently equated.
- **L-16 hysteresis and recovery**: dual-threshold states are non-absorbing; every
  non-terminal state reaches recovery within bounded stimulus. Non-recovery is a
  detected, alarmed condition, never a silent default.

## Amendment (2026-12-10): round 5, laws L-17..L-19

Round-5 stochastic-process and control capabilities (Hawkes branching, VPIN/toxic flow,
Cox competing risks, Weibull software aging, effective bandwidth (Kelly/Courcoubetis),
Kelly networks/shadow pricing, variability buffering law, bullwhip, Little with finite
buffers and ConWIP, Nyquist telemetry aliasing, Cramer-Rao trace efficiency, Kalman
observers, Ashby requisite variety, Holling resilience modes, Buldyrev interdependent
percolation, k-core cascades, critical slowing down) are registered as T-21..T-28,
Q-14..Q-18, P-29, W-17..W-18, X-7..X-8 in `docs/catalog/observability-quant-catalog.md`.

Three laws join the harness:

- **L-17 Little's law consistency**: every queue decomposition satisfies L = lambda W
  within its stated sampling error; a violation is a decomposition bug.
- **L-18 sampling adequacy (Nyquist)**: telemetry declares its sampling rate against the
  shortest signal period it claims to observe; sub-Nyquist metrics are marked aliased,
  never presented as observed.
- **L-19 estimator efficiency disclosure**: every sampling-based estimator reports its
  variance against the Cramer-Rao lower bound, or states why the bound does not apply.
