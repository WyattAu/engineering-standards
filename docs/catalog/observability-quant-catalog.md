# Observability and quant capability catalog

Status: living catalog, founded 2026-12-10 · governed by ADR-0028 (estimator-catalog
registry pattern: new entries land by PR against this file; ADRs only for new laws and
new planes) · consumes the law harness from ADR-0028 (L-1..L-15) · evidence classes:
`counter` (monotonic counter deltas), `recorded` (deterministic math over recorded
data), `law` (property/kani/Lean requirement), `feed` (inherently time-gated input —
value computed here, capture lives in the infrastructure plane).

Each entry: capability, estimator or method (the math), slot (kit:crate), evidence
class. Entries are the source for the kit SPECs when planes are founded; nothing in a
kit SPEC may contradict this catalog.

## obs-queue (queueing decomposition and bounds)

| ID | Capability | Method | Evidence |
|----|------------|--------|----------|
| Q-1 | queue wait vs service time | triple timestamps (enqueue/service-start/done) | `recorded` |
| Q-2 | TTFB vs TTLB | first-byte / last-byte write markers | `recorded` |
| Q-3 | **Kingman VUT decomposition** | Wq approx (rho/(1-rho)) x ((Ca2+Cs2)/2) x Ts; the entry states its validity domain (rho < 1, moderate variability) | `recorded` |
| Q-4 | **min-plus network calculus** | arrival curve alpha, service curve beta; backlog bound = horizontal deviation, delay bound = vertical deviation: D <= sup_t { inf_tau >= t: alpha(tau) <= beta(tau - t) } | `recorded` |
| Q-5 | bufferbloat ratio | queue occupancy vs bandwidth-delay product | `recorded` |
| Q-6 | batching linger latency | linger-window vs fill-level dual timestamps | `recorded` |
| Q-7 | commit wait time | commit-start/sync-done markers; event counts deterministic, durations `feed` | mixed |
| Q-8 | coordinated omission correction | demand-record correction (Tene): fold unissued-probe time into the latency histogram | `recorded` (capture is `feed`) |
| Q-9 | disk await vs hardware service time | iostat await + device counters (kernel) | `counter` |
| Q-10 | runqueue scheduling latency | schedstat + PSI-cpu | `counter` |
| Q-11 | trace variance attribution | per-span variance decomposition (ANOVA over journey spans) | `recorded` |
| Q-12 | futex contention rate | tracepoint counters | `counter` |
| Q-13 | work-conserving vs head-of-line | scheduler policy property laws (per policy: does a blocked head stall non-blocked work?) | `law` |

## obs-window / obs-slo (windowed analytics and SLO formalism)

| ID | Capability | Method | Evidence |
|----|------------|--------|----------|
| W-1 | threshold violation rate | violation events per window over recorded samples | `recorded` |
| W-2 | bad minutes with minimum volume gates | per-minute bucketing + min-volume predicate | `recorded` |
| W-3 | heatmaps (time-x-latency) | 2D bucket aggregation | `recorded` |
| W-4 | multi-window multi-burn-rate conditions | paired fast/slow windows with threshold pairs (SRE policy) | `recorded` |
| W-5 | burn rate + burn rate acceleration | burn series + d(burn)/dt | `recorded` |
| W-6 | SLI coverage ratio | journey registry x SLI registry | `recorded` |
| W-7 | composite dependency ceiling | SLO composition algebra over dependency SLAs | `recorded` |
| W-8 | user-weighted vs request-weighted SLIs | dual aggregation, never mixed silently | `recorded` |
| W-9 | **PASTA failure weighting** | under non-Poisson arrivals, time averages != arrival averages: SLIs weighted by arrival intensity, and every SLI carries an arrival-regime disclosure (PASTA-valid vs weighted) | `recorded` + `law` (L-15) |
| W-10 | metastability / hysteresis / non-recovery | state machine with dual-threshold transitions; oscillation detection; absorbing-state detection | `law` (L-16) |
| W-11 | **distance to bifurcation, loop gain** | saddle-node normal form dx/dt = r + x2: r estimated from recorded state/load pairs; loop gain margin = distance to fold; Bode waterbed integral constraint on autoscaler gain (damping at one timescale amplifies another) | `recorded` |
| W-12 | goodput vs offered load, knee proximity | recorded load curve; knee = statistical curvature detection | `recorded` |
| W-13 | skew and load imbalance | MAD/CV over per-worker counters | `recorded` |
| W-14 | amplification factors | structural fan-out (call graph) + recorded fan-out ratios | mixed |
| W-15 | temporal clustering | clustering over timestamped samples (recorded) | `recorded` |
| W-16 | telemetry drop + sampling completeness ratio | self-instrumentation: dropped/generated counters on the exporters themselves | `counter` |

## rt-perf / rt-proc / rt-alloc (microarchitecture, kernel, memory forensics)

| ID | Capability | Method | Evidence |
|----|------------|--------|----------|
| P-1 | IPC, MPKI | retired/cycles ratio; misses per kilo-instruction (generalizes LLC/TLB rates) | `counter` |
| P-2 | TMAM level-1 topdown | 4 fixed-counter deltas -> retiring/bad-spec/frontend/backend bound | `counter` |
| P-3 | LLC & TLB miss rates, cacheline utilization | perf cache counters + static CachePadded layout audit | `counter` + `law` |
| P-4 | NUMA remote access ratio | node hit/miss counters (numastat/perf node events) | `counter` |
| P-5 | softirq & interrupt saturation | /proc/{softirqs,interrupts} deltas | `counter` |
| P-6 | context switch rate | /proc/<pid>/status ctxt deltas | `counter` |
| P-7 | cgroup CPU throttling | cgroupfs nr_throttled/throttled_usec | `counter` |
| P-8 | pressure stall information | /proc/pressure/{cpu,memory,io} | `counter` |
| P-9 | RSS vs PSS vs USS | /proc status + smaps_rollup | `counter` |
| P-10 | major vs minor page fault rate | /proc/<pid>/stat deltas | `counter` |
| P-11 | kernel reclaim efficiency | vmstat reclaim deltas (scan-to-reclaim ratio) | `counter` |
| P-12 | slab & unaccounted memory | slabinfo + (RSS - sum PSS) = unaccounted | `counter` |
| P-13 | active swap bandwidth vs swap occupancy | vmstat si/so + swap totals | `counter` |
| P-14 | reclaimability | vmstat pools + madvise policy audit | `counter` + `law` |
| P-15 | working set size | PEBS/re-fault sampling (FLAGGED: heavy, not built) | - |
| P-16 | effective clock frequency ratio + **Allan variance & PSD for jitter** | overlapping Allan deviation sigma(tau) + Welch PSD over recorded frequency samples: separates white FM, flicker FM, random walk; clock uncertainty bound feeds Q-7 and any cross-node timing claim | `recorded` |
| P-17 | alloc rate per unit of work | alloc-kit counters over named work units | `counter` |
| P-18 | live set vs resident set | alloc-kit live bytes + rt-proc RSS, composed | `counter` |
| P-19 | allocation churn | alloc + frees per unit | `counter` |
| P-20 | **infant mortality & promotion rate** | size-class x age cohort histograms (TrackingAllocator extension) | `counter` |
| P-21 | allocator fragmentation ratio | allocator stat backends (mimalloc/glibc) | `counter` |
| P-22 | **fragmentation as percolation** | free-space lattice: percolation threshold crossing explains "total free >= request but alloc fails"; needs allocator page maps | `counter` (needs backend maps) |
| P-23 | packing efficiency | payload/(payload+overhead) per size class | `counter` |
| P-24 | **information-theoretic heap diagnostics** | Shannon entropy over the size-class/site histogram; entropy collapse = fragmentation signal | `recorded` |
| P-25 | sawtooth vs staircase trajectory | classifier over recorded RSS series | `recorded` (feed `counter`) |
| P-26 | miss ratio curve + **Che's approximation** | stack-distance distribution (Mattson) -> E[miss] approx per Che 2001; connects working set to miss ratio without exhaustive simulation | `recorded` (trace capture `feed`, flagged heavy) |
| P-27 | STW pause / runtime stalls | quiesce event counters (durations `feed`) | `counter` + `feed` |
| P-28 | CPU overhead percentage | wall-clock derived: EXCLUDED from the deterministic contract; deterministic complement is P-1 instructions/op | `feed` |

## stat-kit (statistics canon; deterministic over recorded data)

| ID | Capability | Method | Evidence |
|----|------------|--------|----------|
| T-1 | tail-to-median ratio | ratio + zero-median law (L-1) | `recorded` |
| T-2 | jitter / MAD | median absolute deviation | `recorded` |
| T-3 | modality | dip test / mode counting | `recorded` |
| T-4 | heavy-tailedness | Hill tail index | `recorded` |
| T-5 | **EVT: Pickands-Balkema-de Haan** | peaks-over-threshold: GPD fit (xi, sigma) on exceedances above threshold u; P99.99+ extrapolation with stated CI; the honest answer to under-sampled tails (pairs with L-4: the read discloses it is EVT-extrapolated, not empirical) | `recorded` |
| T-6 | temporal autocorrelation | lag-k correlation | `recorded` |
| T-7 | **heavy traffic diffusion & long-range dependence** | Halfin-Whitt regime: Q blows up as sqrt(lambda)/(1-rho); Hurst exponent H > 0.5 breaks Kingman's independence assumptions (variance grows t^2H) — Q-3's validity entry links here | `recorded` |
| T-8 | **Che's approximation stack-distance physics** | E[miss] from stack-distance distribution per Che 2001 (see P-26) | `recorded` |
| T-9 | **Wasserstein-1 distance for canary regression** | W1 = mean absolute quantile difference between candidate and baseline distributions: a canary gate that sees tails, not means | `recorded` |
| T-10 | **coherent risk measures** | coherence axiom harness (monotonicity, subadditivity, homogeneity, translational invariance): VaR is disclosed non-coherent; ES satisfies coherence — the risk plane ships laws, not just numbers | `law` (L-14) |
| T-11 | expected shortfall / CVaR of outages | ES over recorded outage-loss distributions (stat-risk generalization) | `recorded` |
| T-12 | error concentration | HHI/Gini over error distributions (analytics-kit reuse) | `recorded` |
| T-13 | survival analysis, right censoring | Kaplan-Meier over window-truncated samples (censoring disclosed) | `recorded` |
| T-14 | stationarity vs drift vs periodicity | drift regression + autocorrelation periodicity peaks | `recorded` |
| T-15 | Wilson score CI on SLIs | Wilson lower bound on binomial proportion; pairs with minimum-volume gates | `recorded` |
| T-16 | USL coefficients + Amdahl serial fraction | nonlinear fit (Amdahl = USL with beta = 0) | `recorded` |
| T-17 | knee proximity | curvature detection on the recorded load curve | `recorded` |
| T-18 | marginal cost per nine | d cost / d nines over a recorded cost curve | `recorded` |
| T-19 | OLS/HAC regression | extracted from trade-tester sim-harness | `recorded` |
| T-20 | bootstrap, hypothesis tests, robust estimators | seeded, replayable | `recorded` |

## sec-kit (posture; deterministic)

| ID | Capability | Method | Evidence |
|----|------------|--------|----------|
| X-1 | unauthenticated internet-facing entry points | route/auth matrix + penthera ingestion | `counter` + `recorded` |
| X-2 | minimum attack path length | weighted shortest path over the trust graph | `recorded` |
| X-3 | blast radius | reverse reachability | `recorded` |
| X-4 | privilege escalation surface | policy matrix analysis | `recorded` |
| X-5 | **common-cause failure correlation** | shared-dependency reverse reachability = correlated failure domain (same math as X-3) | `recorded` |
| X-6 | runtime-reachable vulnerabilities | FLAGGED: needs call-graph or eBPF investment; until then per-advisory reachability decision records (the dalek-D2 pattern) | - |

## Laws (binding every entry above)

| Law | Statement | Tier |
|-----|-----------|------|
| L-1 | zero denominator resilience | proptest + kani |
| L-2 | additivity/aggregatability: shard + merge = monolithic | property |
| L-3 | scale invariance | property |
| L-4 | distributional honesty: every read carries its sample-count tier; EVT-extrapolated reads are marked as such (T-5) | construction + gate |
| L-5 | causal isolation: toggling dependency X under fixed seed leaves unaffected outputs byte-identical | differential |
| L-6 | graceful degradation fidelity: injected loss follows the documented degraded path | fault-injection property |
| L-7 | user impact coupling: every SLI names the journey it proxies | inventory gate |
| L-8 | queue-vs-processing separation | construction |
| L-9 | counter delta integrity | kani/property |
| L-10 | observer effect bound: instrumentation states its overhead bound | construction + iai |
| L-11 | Simpson guard: aggregate reported next to segments; sign reversals surfaced | property detector |
| L-12 | survivorship and denominator reconciliation | inventory gate + property |
| L-13 | Goodhart resistance: adversarial search shows gaming degrades the objective, or structural impossibility recorded | adversarial property |
| **L-14** | **risk measure coherence**: risk estimators either satisfy the coherence axioms (monotonicity, subadditivity, positive homogeneity, translational invariance) or are disclosed non-coherent (VaR is disclosed non-coherent; ES is coherent) | property over the axiom set |
| **L-15** | **arrival-regime disclosure (PASTA validity)**: SLIs computed over non-Poisson arrival regimes are weighted by arrival intensity and disclose the regime; time-average and arrival-average are never silently equated (W-9) | construction + property |
| **L-16** | **hysteresis and recovery**: dual-threshold states must be non-absorbing (every non-terminal state reaches recovery within bounded stimulus) — non-recovery is a detected, alarmed condition, never a silent default | property (state machine) |
