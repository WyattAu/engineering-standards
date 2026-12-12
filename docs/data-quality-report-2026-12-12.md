# Data quality report (Q1-3 gate), 2026-12-12

Status: first run of the data-quality gate over the trade-tester data
plane. Tool: `bar-quality` from bar-store-kit 0.2.0 (commit e693ba3).
Owner: WyattAu estate ops.

The gate runs BEFORE any research consumes a tape. It reports instead
of refusing, so historical captures are triaged (repaired at source,
quarantined, or retired) without weakening the store contract.

## Scope

Checked (the Bar/Tick-shaped captures):

| capture | files | why |
|---|---|---|
| `updown/binance-1s.jsonl` | 1 | Binance 1s klines |
| `hl/record/trades-*.jsonl` | 629 | Hyperliquid trades (uncompressed) |
| `hl/record/trades-*.jsonl.zst` | 3 of 102 | spot check through stdin |
| `hl/candles-1h-*.jsonl` | 199 | Hyperliquid 1h candles |
| `binance/BTCUSDT-1d.jsonl` | 1 | Binance 1d candles |
| `updown/pm-trades.jsonl` | 1 | Polymarket trades |

Excluded, not Bar/Tick tapes: `hl/record/l2-*` (book snapshots),
`updown/pm-book*` (book rotations), `updown/paper-journal.jsonl` (quote
journal), `updown/mids-cache.npz` (derived array).

## The gate

Checks per file, each a streaming counter plus bounded examples:

| check | what it counts |
|---|---|
| C1 parse | lines that do not parse into Bar/Tick; string-encoded numbers are coerced and counted as `coerced` |
| C2 monotonic | timestamps smaller than the previous one (reversals) |
| C3 duplicates | repeated timestamps (adjacent or not) and rows bit-identical to an earlier row |
| C4 gaps | deltas above 10x the nominal interval (parameter; the 10 largest kept) |
| C5 staleness | newest timestamp older than `--stale-after` (default 24h) vs now |
| C6 outliers | non-positive price, negative volume/size, and log-return jumps above 8 sigma of a trailing 500-return window (advisory) |
| C7 schema | `high >= max(open, close)`, `low <= min(open, close)`, non-finite values, negative timestamps, reported per row |

Verdict: `quarantine` on any C1 failure, C2 reversal, C3 duplicate,
absolute C6 violation, C7 violation, or (bar tapes) C4 gap. C6 jumps and
C5 staleness are advisory columns, never the sole quarantine reason.

Reproduce (from the trade-tester `data/` directory):

```
bar-quality updown/binance-1s.jsonl --interval 1s --json out.json
bar-quality hl/record/trades-*.jsonl --interval tick --json out.json
bar-quality hl/candles-1h-*.jsonl --interval 1h --json out.json
bar-quality binance/BTCUSDT-1d.jsonl --interval 1d --json out.json
bar-quality updown/pm-trades.jsonl --interval tick --json out.json
```

## Per-asset table

Counts are findings (a row can raise several checks). C4 is `n/a` for
event tapes (no nominal interval). C5 is a freshness column. C6 includes
advisory jumps.

| file | rows | C1 | C2 | C3ts | C3row | C4 | C5 | C6 | C7 | verdict |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| `updown/binance-1s.jsonl` | 2,288,356 | 120 | 0 | 2,515 | 2,515 | 142 | fresh | 2,975 | 0 | QUARANTINE |
| `hl/record/trades-*.jsonl` (629) | 48,926,983 | 15 | 42,469 | 32,018,487 | 3,180,283 | n/a | 503 stale / 126 fresh | 70,946 | 0 | QUARANTINE (629/629) |
| `hl/record/trades-*.jsonl.zst` (3 spot) | 86,654 / 4,327 / 69,293 | 0 | 4,330 / 0 / 4,326 | 8,652 / 4,326 / 69,278 | 8,652 / 4,326 / 69,277 | n/a | stale | 0 | 0 | QUARANTINE |
| `hl/candles-1h-*.jsonl` (199) | 172,275 | 0 | 0 | 0 | 0 | 0 | 20 stale / 179 fresh | 175 | 0 | HEALTHY (199/199) |
| `binance/BTCUSDT-1d.jsonl` | 3,392 | 0 | 0 | 0 | 0 | 0 | fresh | 1 | 0 | HEALTHY |
| `updown/pm-trades.jsonl` | 1,889,024 | 0 | 178,942 | 1,879,761 | 1,800,490 | n/a | stale | 67 | 0 | QUARANTINE |

Totals: 834 file reads, 53,440,304 rows. 200 healthy file reads
(candles, BTCUSDT-1d) and 634 quarantined (the trades family, the 3
spot-checked rotations, binance-1s, pm-trades).

The 5 largest trades files, for scale:

| file | rows | C2 | C3ts | C3row | C6 |
|---|---:|---:|---:|---:|---:|
| `trades-BTC-20261203.jsonl` | 1,571,048 | 2 | 1,213,941 | 112,070 | 4,260 |
| `trades-BTC-20261204.jsonl` | 1,495,326 | 1 | 1,173,355 | 113,018 | 3,652 |
| `trades-BTC-20261205.jsonl` | 1,382,488 | 2 | 1,057,795 | 114,640 | 3,270 |
| `trades-HYPE-20261203.jsonl` | 926,498 | 3 | 740,860 | 42,743 | 1,945 |
| `trades-BTC-20261207.jsonl` | 868,077 | 5 | 627,999 | 88,643 | 2,084 |

## What each failure means

### `hl/record/trades-*.jsonl` (all 629 files)

- C3ts: multiple fills share one millisecond. On a trade tape this is
  structural: the venue stamp is per fill, many fills land in one ms.
  The store's strictly-increasing contract cannot hold for ticks
  without a tie-break (tid or a sequence number).
- C2: 42,469 real reversals across 619 files: the writer emits rows out
  of order (WS batches, not a sorted stream).
- C3row: 3,180,283 exact duplicate rows, i.e. replayed blocks. Example:
  `trades-@190-20260903.jsonl` is 3 unique lines repeated about 4,499
  times each (13,494 duplicate rows of 13,497).
- C1: 15 torn lines (truncated or interleaved JSON) in BTC, HYPE, LIT
  files, e.g. `trades-BTC-20261207.jsonl` line 516475.
- C6 jumps are advisory (bid/ask bounce on trade prices).

Verdict: quarantine the whole family. Fix at source: dedupe on write and
sort by (time, tid), or declare the tick tape a non-strict format with a
documented tie-break. Then re-run the gate.

### `updown/binance-1s.jsonl`

- C1: 120 rows are `{"t": null, "o": null, ...}` (a stretch of null
  klines starting around line 1952964).
- C3ts/C3row: 2,515 same-second klines written twice (all of them also
  exact duplicate rows).
- C4: 142 gaps above 10s; the largest: 34,014,000 ms (9h27m), then
  33,315,000, 25,147,000, 20,420,000, 10,367,000, 8,939,000 ms.
- C6: 2,975 advisory 1s jumps (crypto fat tails, expected at 1s).

Verdict: quarantine. Fix: drop the null stretch, dedupe same-second
klines at the writer.

### `updown/pm-trades.jsonl`

- `t` is in SECONDS (10-digit), while the store contract is
  milliseconds: under the ms reading nearly every row repeats a
  timestamp (C3ts 1,879,761) and the tape reads as stale (1970 + 56y).
- C2: 178,942 reversals: rows arrive in receive order, not trade order.
- C3row: 1,800,490 exact duplicate rows.

Verdict: quarantine. The adapter must scale `t` to ms and sort by
(`t`, `rcv`) (or keep `rcv` as the timestamp), then dedupe.

### `hl/candles-1h-*.jsonl` and `binance/BTCUSDT-1d.jsonl`

Healthy: no parse failures, reversals, duplicates, gaps, or schema
violations. 175 advisory jumps across the candles (max 7 in ZETA),
expected for 1h crypto bars.

## Gate decisions

| asset | decision |
|---|---|
| `hl/candles-1h-*.jsonl` | healthy, consumed by trading-kit |
| `binance/BTCUSDT-1d.jsonl` | healthy |
| `hl/record/trades-*.jsonl` | QUARANTINE: writer replay + unsorted + same-ms fills |
| `updown/binance-1s.jsonl` | QUARANTINE: null rows + 2,515 duplicate klines |
| `updown/pm-trades.jsonl` | QUARANTINE: seconds timestamp + unsorted |

Follow-ups, ranked by blast radius: (1) trades writer replay/dedupe,
(2) the tick tie-break contract, (3) pm-trades timestamp unit + order,
(4) binance-1s nulls and duplicates, (5) run the remaining 99 compressed
trades rotations through `zstd -dc | bar-quality -` before trusting
them.
