# Quant workshop handbook

How to run the workshop: setup, data, research, backtest, risk, execution, and where each decision lives. One section per workstream of `QUANT-WORKSHOP-ROADMAP.md`; every command here is the command that was actually run in its sprint.

## The shape

- **One data contract**: `bar-store-kit` owns the stored format (validated Bar/Tick inside the estate.data envelope). Every tool reads or writes through it.
- **One quality gate**: `bar-quality` runs before research consumes data. A quarantined tape is not silently accepted.
- **One research split**: interactive work on the workstation; batch work on hosting01 via `research-submit.sh`.
- **One execution boundary**: `docs/execution-boundary.md` is the authority on what can move money.

## Data

```sh
bar-quality path/to/tape.jsonl --interval 1s --json findings.json   # the quality gate (C1..C7)
bar-snapshot take  data/family  family.snapshot.json                # immutable inputs
bar-snapshot verify data/family family.snapshot.json                # refuses a mutated snapshot
```

Rules: a tape that cannot meet strictly increasing timestamps is quarantined, never loosened (Q1-6's repair is reversible: originals archived under `/fast/trade-tester-data/archive/`, repaired copies separate). The inventory of every asset is `docs/quant-data-inventory.md`; the first quality report is `docs/data-quality-report-2026-12-12.md`.

## Research compute

```sh
research-submit.sh submit --name my-batch -- 'command using $RESEARCH_OUT'
research-submit.sh status --porcelain
research-submit.sh fetch my-batch
```

Under ~2 minutes and single-core: local. Over ~5 minutes or multi-core: remote. hosting01 is root@192.168.0.120 (key in `~/.config/opencode/keys/`), 32 threads, scratch under `/var/tmp`. Repo-backed work travels by git push + ssh pull; data by rsync. Details: `docs/research-vm.md`.

## Kernels

The numeric substrate: `num-linalg` (solve, inverse, cholesky, qr, least_squares, eigen_symmetric), `algo-stream` (nearest-rank percentiles, rolling statistics), `algo-accum` (compensated sums), `math-cat`/`math-graph` (laws and reachability). Every kernel carries its proof ladder in its REQUIREMENTS.md: oracle differential, residual-bound property, kani on the guard/index math (FP pipelines stay at the property tier - the documented CBMC wall).

## Risk and portfolio

Not yet built (Q4 of the roadmap). The kernels it will use exist; the workstream starts with the risk-metric kernels (VaR, CVaR, drawdown, beta) against hand-computed scenarios.

## Execution

The boundary doc is the law: one real-money signer (the Hyperliquid API wallet, 0600 file), paper by default, live only through the armed executors. Read `docs/execution-boundary.md` before touching anything that signs. The kill switch is `data/HALT` in the trade-tester tree; the drill script verifies both executors.

## Accounting

Not yet built (Q6). The substrate is `double-entry` + `money` (deliberately divergent: ledger integers vs decimal money, documented in `double-entry/src/money.rs`).

## Knowledge

- Every sprint writes its research log entry and its report doc; `docs/ROADMAP-2027-2031.md` is the ACTIVE estate roadmap, `ROADMAP-2026-2031.md` the sprint-level companion, `QUANT-WORKSHOP-ROADMAP.md` this workshop's catalog.
- A decision that is expensive to reverse gets an ADR; a measured finding goes into the survey docs with file:line evidence.
- The rule that keeps this honest: no claim without its proof tier (construction witness, property test, kani, loom, or Lean).
