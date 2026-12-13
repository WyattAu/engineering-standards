# Quant workshop roadmap (untimed work)

Status: companion detail. Strategic counterpart: `ROADMAP-2027-2031.md`
(ACTIVE) and `ROADMAP-QUANT.md`; sprint detail: `ROADMAP-2026-2031.md`.

The companion to `ROADMAP-2026-2031.md`. That document schedules the
estate's maintenance and decisions around real dates. This one catalogs
every piece of work that depends on NO date and NO external party: work
a session can start and finish on its own evidence. The goal is the
workshop's scale: a quant research and trading estate where data,
research kernels, simulation, risk, execution, accounting and machine
learning run on one verified substrate.

Status: adopted 2026-12-10. Owner: WyattAu estate ops. Sprints here are
pullable in any order unless a listed dependency says otherwise; each is
gated by its own evidence, not a calendar.

## The no-time-gate rule (what this document excludes)

An item belongs here only if nothing outside the session can block it.
Excluded, with their home:

| Excluded | Why | Home |
|---|---|---|
| Tailscale enrollment | needs an owner key | ROADMAP-2026-2031 S4 |
| Forgejo CI-standby decision | ADR deadline | ROADMAP-2026-2031 S8 |
| EvergreenShims migration | blocked on a foreign slice | ROADMAP-2026-2031 S3 |
| chrono -> jiff migration | owner decision first | ROADMAP-2026-2031 S6 |
| Pricing contract | owner decision | ROADMAP-2026-2031 S9 |
| Quarterly sweeps, annual reviews | calendar | ROADMAP-2026-2031 cadences |
| Ferro reds, lru-policy landing | in-flight agents | ROADMAP-2026-2031 S1-S2 |

Everything below is pullable now. Items that need a repo read first say
so: the workshop's rule is measure before you build, so a design read
is a step, never an assumption.

## What "scale" means here

| Axis | Today | The workshop target |
|---|---|---|
| Data | trade-tester capture, marketdata-kit, feed-server | years of tick and bar history, reproducible snapshots, one storage contract (estate.data envelopes) |
| Compute | workstation + hosting01 (32 threads) + R730 | batch research on hosting01, interactive on the workstation, the split automated |
| Repos | ~300, 15+ kits | a workshop of domain kits (quant-data, research, risk) that compose like the primitives already do |
| Research velocity | ad-hoc analyses in plychart | a notebook-to-kit pipeline: an analysis graduates to a tested kernel when it repeats |
| Verification | kani/loom/Lean on infrastructure | the same ladder on the NUMERIC kernels (bit-exact oracles, residual bounds, kani on index math) |
| Agents | multi-session, restart-resilient | work queued as sprints with gates, no human babysitting between gates |

---

# Workstream Q1: the quant data plane

The workshop lives or dies on data: one ingestion contract, one storage
format, one quality gate.

## Q1-1: Data inventory and lineage

**Goal**: a registry of every market/price/position data asset the estate holds, with source, schema, freshness and owner.
**Workflow**: read trade-tester's capture paths, marketdata-kit's feeds, feed-server's surfaces, ledger-pg's books; write `docs/quant-data-inventory.md` with one row per asset (source, schema, cadence, freshness check, consumer); flag assets with no freshness check.
**Gate**: the inventory doc exists and every row names a consumer or a retirement verdict.

## Q1-2: The tick/bar storage contract

**Goal**: one format for time series storage, estate.data-enveloped, versioned.
**Workflow**: compare what exists (trade-tester data dir, marketdata-kit caches, plychart inputs) for schema drift; design the envelope payload (symbol, interval, OHLCV+ticks, provenance, monotonic timestamp invariant); implement as a small crate (single responsibility: `bar-store` or extend an existing kit) with read/write/append + validation; property tests: append order, roundtrip, no duplicate timestamps.
**Gate**: 3 existing data paths read through it, byte-identical outputs.

## Q1-3: Data quality gate

**Goal**: a check that runs before any research consumes data: gaps, duplicates, non-monotonic timestamps, stale feeds, outliers by documented rule.
**Workflow**: write the checks as a library function set (testable) plus a CLI; each check returns structured findings (never panics on hostile data); run it over the real captures and write the first report.
**Gate**: the report exists; every failing asset is either fixed at source or quarantined.

## Q1-4: Historical backfill

**Goal**: fill the history the research needs from the sources the estate has.
**Workflow**: identify each source's depth (free APIs, exchange archives, saved captures); write idempotent backfill jobs (resumable, rate-limit aware, provenance-stamped); verify by sampling against the live feed.
**Gate**: a documented history range per symbol with a provenance stamp per batch.

## Q1-5: Snapshot and replay

**Goal**: research inputs are immutable: a snapshot taken once replays bit-identically.
**Workflow**: content-addressed snapshot (hash the envelope), a loader that refuses a mutated snapshot, and a replay test that reruns a study from the snapshot.
**Gate**: two runs from one snapshot produce identical results.

---

# Workstream Q2: research kernels (numeric rigor)

Every analysis plychart carries graduates into a tested kernel when it repeats. The estate owns num-linalg, math-cat/math-graph, algo-accum, algo-stream.

## Q2-1: num-linalg depth

**Goal**: the decompositions quant research actually uses: eigen (symmetric), least squares (QR), SVD (small), covariance.
**Workflow**: design read plychart's stats/factor/svi needs; implement one at a time with the estate rigor ladder (property tests vs a naive oracle, kani on index/dimension math, residual bounds documented); iai benches.
**Gate**: each new fn has an oracle differential and a documented error bound.

## Q2-2: rolling statistics in algo-stream

**Goal**: the windowed estimators (rolling mean, var, min/max, median, EWMA) as O(1)-per-sample structs, since plychart recomputes windows.
**Workflow**: one struct per estimator with an incremental-update contract; property test each against its naive recompute; kani for the ring-index math.
**Gate**: plychart's hand window loops replaced where a differential passes.

## Q2-3: distribution and hypothesis toolkit

**Goal**: the stats primitives research keeps re-deriving: normal/t/chi2/f distribution functions, quantiles, p-values, bootstrap resampling.
**Workflow**: implement with published reference algorithms, differential against known table values (hardcoded published critical values as tests), document precision.
**Gate**: table-value tests pass to the documented precision.

## Q2-4: time-series estimators

**Goal**: ACF/PACF, Hurst, GARCH fits, cointegration tests, Kalman filter: the plychart analyses as tested kernels.
**Workflow**: one per sprint; each with a reference implementation oracle (a naive or textbook formula), convergence tests on synthetic series with known parameters.
**Gate**: parameter recovery on synthetic data within documented tolerance.

## Q2-5: the numerical oracle corpus

**Goal**: golden datasets: known-input/known-output vectors for every numeric kernel, so future optimizations cannot silently drift.
**Workflow**: generate from the reference implementations, store as estate.data envelopes, wire into the kit tests.
**Gate**: every published kernel has an oracle file consumed by its tests.

---

# Workstream Q3: simulation and backtesting

## Q3-1: the backtest engine contract

**Goal**: one event-driven backtest loop (bar and tick), deterministic, fee/slippage/fill model pluggable.
**Workflow**: design read trade-tester's tick-search and plychart's Monte Carlo; define the event enum, the fill model trait, the accounting hook; property tests: no look-ahead (a documented invariant test per model), cash conservation (sum of PnL + fees = equity change), determinism (same seed, same fills).
**Gate**: the invariants hold over random strategy inputs.

## Q3-2: fill and cost models

**Goal**: a library of documented models: immediate, queue-position, square-root impact, fee schedules.
**Workflow**: implement each as a trait impl with parameter docs and unit tests on constructed scenarios.
**Gate**: each model reproduces a hand-computed scenario exactly.

## Q3-3: strategy harness

**Goal**: the workshop's first real strategies (mean-reversion, momentum, market-making on the capture data) run through the engine end to end.
**Workflow**: implement 3 strategies as trait impls, run over the snapshot data, produce the standard report (equity curve, drawdown, exposure, turnover).
**Gate**: each strategy produces a reproducible report from a pinned snapshot.

## Q3-4: Monte Carlo and scenario generation

**Goal**: the plychart Monte Carlo generalized: block bootstrap, regime-shuffled paths, stress scenarios, with the estimator uncertainty reported.
**Workflow**: one path generator per scenario class, property test the stationary-preserving shuffles, report confidence bands.
**Gate**: generators preserve the documented statistics of their source series.

## Q3-5: walk-forward and multiple-testing discipline

**Goal**: the anti-overfitting harness: walk-forward splits, deflated metrics, a documented trial-count register.
**Workflow**: implement the splitter, the metric deflators (sharp-ratio deflation by trial count), and a register file that every strategy run appends to.
**Gate**: a strategy's reported result carries its deflated metric and its trial count.

---

# Workstream Q4: risk and portfolio

## Q4-1: risk metric kernels

**Goal**: VaR (historical, parametric), CVaR, drawdown, beta, factor exposures, position sizing (Kelly half and volatility target) as tested fns.
**Workflow**: each with a hand-computed scenario test plus property invariants (VaR <= CVaR, drawdown monotone).
**Gate**: invariants and scenarios pass.

## Q4-2: portfolio construction

**Goal**: weights from signals under constraints: equal, inverse-vol, mean-variance (through the new num-linalg solve), risk parity, with a constraint solver that reports infeasibility instead of panicking.
**Workflow**: one allocator per sprint, property test the invariants (weights sum to 1 in full investment, respecting bounds else infeasible), differential against the closed-form where one exists.
**Gate**: every allocator has an invariant suite and a documented failure mode.

## Q4-3: exposure and limits

**Goal**: the workshop's risk limit system: per-instrument, per-factor, gross/net, drawdown kill-switch, all configured as data.
**Workflow**: a limits engine crate (evaluate positions against data-defined limits, return structured breaches), tests for each breach class, and a dry-run mode over the backtest outputs.
**Gate**: a backtest run reports limit breaches it actually had.

## Q4-4: reconciliation of risk numbers

**Goal**: cross-check the risk kernels against plychart's analyses (the same math, two implementations) and against any broker statement the estate holds.
**Workflow**: differential each kernel against its plychart counterpart; reconcile against statement-camt inputs where applicable.
**Gate**: every kernel has a differential row, and every mismatch has a verdict.

---

# Workstream Q5: execution and settlement

## Q5-1: execution boundary review

**Goal**: know exactly what trade-tester can do today: paper, live, which venues, what authority.
**Workflow**: read trade-tester's x402/Uniswap surfaces, pay-kit, and the wallet path; write `docs/execution-boundary.md`: what signs what, where keys live (never pasted), what the safety limits are.
**Gate**: the boundary doc's claims are each checked against the code.

## Q5-2: paper-trading loop

**Goal**: strategies execute against the live feed in paper mode with the real fill models, positions and PnL ledgered.
**Workflow**: wire the strategy harness to the feed, a paper broker (fills from the live book approximation), and the ledger; a session report each run.
**Gate**: a full session runs unattended and reconciles its own ledger.

## Q5-3: order lifecycle hardening

**Goal**: the order state machine (pending/open/partial/filled/cancelled/rejected) proven against hostile sequences: cancel races, partial fills, rejects.
**Workflow**: model the FSM in a pure crate, loom or kani the sequences (bounded), property test against a naive model.
**Gate**: no state sequence reaches an inconsistent state.

## Q5-4: settlement reconciliation

**Goal**: fills reconcile to positions to cash to statements, penny-exact, via the accounting stack (double-entry, money).
**Workflow**: define the posting rules (trade, fee, funding), implement the reconciler, property test: any fill sequence nets to the ledger's trial balance.
**Gate**: a captured day reconciles with a zero residual.

---

# Workstream Q6: accounting and reporting

## Q6-1: trading books in double-entry

**Goal**: the workshop's books: positions, PnL, fees, funding, realized/unrealized, as postings.
**Workflow**: define the chart of accounts, posting rules per event, then the statement builders on top.
**Gate**: a backtest day's postings balance and the PnL statement matches the engine's equity change.

## Q6-2: performance reporting

**Goal**: the standard report: returns table (daily/monthly), drawdown, rolling stats, exposure, attribution, all reproducible from a snapshot.
**Workflow**: build on the Q3 report contract; renderer-agnostic (markdown + csv first).
**Gate**: one command, one snapshot, one report, bit-reproducible.

## Q6-3: tax and regulatory surfaces

**Goal**: the estate's existing VAT/tax kits applied to trading activity where the jurisdiction requires it: realized-gain lots (FIFO/avg), wash-sale awareness (documented, not implemented advice), statement outputs.
**Workflow**: design read vat-kit, sales-tax, statement-camt; implement lot tracking as a pure crate with property tests (lots conserve quantity and cost).
**Gate**: lot tracking conserves quantity and cost on random fills.

## Q6-4: the books' audit trail

**Goal**: every posting carries provenance (which fill, which model, which snapshot) and the chain is tamper-evident via the audit kit.
**Workflow**: extend the posting schema, wire tamper-audit's chain to the ledger writes (it is already atomic-write-safe).
**Gate**: an altered ledger entry is detected by the chain check.

---

# Workstream Q7: ML and alpha research

## Q7-1: experiment discipline for the workshop

**Goal**: every model run is a registered experiment: config, data snapshot hash, seed, metrics, artifact path.
**Workflow**: adapt the estate's ML experiment skill (config-first, seeds, baselines, champion tracking) into a small runner crate + a registry file; the latent-oracle trainer is the first adopter.
**Gate**: a run is reproducible from its registry row alone.

## Q7-2: feature pipeline

**Goal**: the research features (returns, volatility, microstructure, cross-sectional ranks) as tested vectorized kernels over the bar-store.
**Workflow**: one feature family per sprint with look-ahead-proof tests (a feature at t never reads t+1: enforced by a shifting test).
**Gate**: every feature has a no-look-ahead test.

## Q7-3: model zoo with honest evaluation

**Goal**: simple baselines first (linear, GBM, ridge on factors), then the deep models (the trainer), each evaluated with the Q3-5 deflation discipline.
**Workflow**: one model per sprint: train harness, walk-forward eval, the report row.
**Gate**: every model's result carries a baseline comparison and a deflated metric.

## Q7-4: the champion register

**Goal**: one table: the best model per task, its metrics, its snapshot, its SHA. Promotion requires beating the champion on the walk-forward with the deflated metric.
**Workflow**: a registry file maintained by the runner crate; the promotion policy is data, not prose.
**Gate**: every promotion row cites the run that earned it.

---

# Workstream Q8: verification for quant code

The rigor ladder applied to numbers: the workshop's differentiator is that its kernels are PROVEN, not just plausible.

## Q8-1: bit-exact oracles for every numeric kernel

**Goal**: every kernel in Q2-Q4 has a reference oracle (naive or textbook) and a differential test at full input domain sampling, plus kani on its index/overflow math.
**Workflow**: one kernel per sprint; the oracle lives beside the kernel; a coverage report lists kernels without oracles.
**Gate**: zero kernels without an oracle row.

## Q8-2: floating-point contracts

**Goal**: each kernel documents its precision contract (residual bound, ULP tolerance, or exactness) and a test that asserts it on adversarial inputs (ill-conditioned matrices, catastrophic cancellation cases).
**Workflow**: write the contract in the doc comment, the adversarial test, and the measured bound into REQUIREMENTS.md.
**Gate**: every kernel's contract is measured, not asserted.

## Q8-3: kani on the quant state machines

**Goal**: the FSM classes (order lifecycle, backtest events, limit engine) model-checked like the infrastructure.
**Workflow**: kani harnesses on bounded sequences with invariants (cash conservation, order consistency); where CBMC walls, document and leave at property tier.
**Gate**: each FSM has a harness or a documented wall with its property-test replacement.

## Q8-4: the workshop scorecard

**Goal**: the audit section for quant kits: rigor cell per kernel (oracle yes/no, contract measured, kani, coverage), reported by the estate audit.
**Workflow**: extend estate-audit's report for the quant kit repos (they are registered already); add the scorecard doc.
**Gate**: the scorecard renders and the audit stays at its pre-existing floor.

---

# Workstream Q9: platform and operations

## Q9-1: the research VM split

**Goal**: batch research (grids, Monte Carlo, training) offloads to hosting01 automatically; interactive work stays local.
**Workflow**: a submit script (rsync or git push + detached run + result pull), a queue convention (one dir per job), a status command; the split rule documented.
**Gate**: a 20-minute research batch completes remotely and its results land locally.
**Implementation**: `scripts/research-submit.sh` (subcommands `submit`, `status`, `fetch`, `clean`, `self-test`); the split rule, transport choice, and queue convention are documented in `docs/research-vm.md`.

## Q9-2: dashboards for the workshop

**Goal**: the Tachyon or hosting-api dashboard shows: data freshness, latest backtest, risk breaches, champion table, ledger balance.
**Workflow**: read the dashboard stack; add five widgets backed by files the Q-workstreams already produce.
**Gate**: each widget's data source is a checked file, not a mock.

## Q9-3: paper-trading service supervision

**Goal**: the paper loop runs as a supervised service (systemd user unit or the estate's supervisor pattern) with health signals and restart-on-missing-health (the fleet rule: watchdogs over hope).
**Workflow**: unit file, health endpoint, a timer that restarts on stale heartbeat.
**Gate**: kill the process; the watchdog restores it within a minute.

## Q9-4: secrets and keys for the workshop

**Goal**: the workshop's keys (data APIs, paper broker) live in the estate's key-file/Vault pattern, never in repos or YAML.
**Workflow**: inventory the keys needed, wire each through 0600 files read at spawn, document rotation.
**Gate**: a repo grep for key-shaped strings returns zero in the workshop repos.

---

# Workstream Q10: knowledge and docs

## Q10-1: the workshop handbook

**Goal**: a reader can run the workshop from the docs: setup, data, backtest, report, risk, execution boundary, the decision log.
**Workflow**: one section per workstream, each with the exact commands, written as you go (a sprint's exit includes its doc section).
**Gate**: a fresh clone runs the quickstart commands successfully.

## Q10-2: the research log

**Goal**: every research conclusion (an analysis, a rejected hypothesis, a model result) is a dated entry with its evidence, so nothing is re-litigated from memory.
**Workflow**: a log file per workstream (markdown, table of entries: date, question, method, result, artifact pointer); agents append at each sprint.
**Gate**: the log covers every merged research commit.

## Q10-3: ADRs for the workshop's load-bearing choices

**Goal**: the choices that would be expensive to reverse get ADRs: storage contract, backtest invariants, execution boundary, accounting rules.
**Workflow**: write each ADR at the sprint that decides it, not after.
**Gate**: every load-bearing decision in the workshop has an ADR or a documented rejection.

---

# Sequencing

The workstreams are parallelizable, but the dependencies create a natural order for a single agent stream:

```
Q1-1/Q1-2 (data contract)
      |
      v
Q2-1/Q2-2 (kernels)  -->  Q8-1/Q8-2 (oracles)  -->  Q3-1 (backtest engine)
      |                                                  |
      v                                                  v
Q4-1 (risk kernels)                                   Q6-1 (books) --> Q6-4 (audit trail)
                                                         |
Q5-1 (boundary review, anytime)                           v
      |                                            Q3-3 (strategies) --> Q7-1 (experiments) --> Q7-2/Q7-3
      v
Q5-2 (paper loop) --> Q9-3 (supervision)
```

Pullable-anytime items (no dependency): Q1-1, Q5-1, Q8-4, Q9-1, Q10-1/Q10-2/Q10-3, and every Q2 kernel that has no plychart design-read pending.

## Execution state (2026-12-10)

| Sprint | State |
|---|---|
| Q1-1 data inventory | done (ff8ea19): 49 assets, 12 sources, 32 no-check rows triaged |
| Q1-2 storage contract | done: bar-store-kit 0.1.0 (the envelope JSONL, validated Bar/Tick), adopted by trading-kit on 199 candle files |
| Q1-3 quality gate | done: bar-store-kit 0.2.0 (`bar-quality` CLI + `quality` module, 4bef66a); first report `data-quality-report-2026-12-12.md` (a4d1258): 3 asset families quarantined, candles and BTCUSDT-1d healthy |
| Q1-4/Q1-5 | pending |
| Q2 kernels | Q2-1 done (num-linalg 0.2.0: qr, least_squares, eigen_symmetric - oracle + residual laws, kani guards, real iai counters); Q2-3 done (num-stats 0.1.0: normal/t/chi2/F distributions, quantiles, p-values, bootstrap - table-value oracles, kani guards, iai counters; plychart's hand normal quantile/erf absorbed); Q2-2/Q2-4/Q2-5 pending |
| Q3 backtest | pending |
| Q4 risk | pending |
| Q5-1 boundary review | done (e73725c): one real-money signer, 4 weaknesses found |
| Q5-1 boundary fixes | in flight: carry arm-gate, canonical HALT, drill, stale adr signer |
| Q5-2..Q5-4 | pending (gaps listed in the boundary doc) |
| Q6/Q7/Q8 | pending |
| Q9-1 research VM split | done (5096387): scripts + self-tests; remote gate VERIFIED 2026-12-12 (verify-remote ran 52s on hosting01, fetched back, output confirmed) |
| Q10 docs | Q10-1 started: docs/quant-workshop-handbook.md (the shape, data, research split, kernels, execution, knowledge sections) |

Data-freshness follow-up (from Q1-1): the tape watchdog's unsafe writer
mappings fixed with a regression test, the Polymarket 46G tape now
age-checked, 15 asset rows wired (no-check 32 -> 17), 5 retirement
candidates archived reversibly (trade-tester bd31b49, ae63aa2, 73711b9;
aff7b75).

## The workshop's own scorecard (re-measured each quarter)

| Metric | Target direction |
|---|---|
| Kernels with oracle differential | up (gate: 100%) |
| Data assets with freshness check | up (gate: 100%) |
| Backtest invariants proven | up (cash conservation, no look-ahead per model) |
| Strategies with deflated reports | up |
| Champion promotions with cited runs | up |
| Time from idea to reproducible report | down |
| Manual steps in a research loop | down (the split and the queue remove them) |
