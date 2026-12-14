# Research log: quant workshop

Every research conclusion lands here as a dated entry with its evidence. One row per sprint or investigation; the artifact column is the durable record. Newest first.

| Date | Question | Method | Result | Artifact |
|---|---|---|---|---|
| 2026-12-13 | What is the backtest engine's contract? | Design read of trade-tester's loop, then bt-engine built from traits | `bt-engine` 0.1.0: events, fill/cost/strategy traits; cash + position conservation kani-proven (3/3), no look-ahead by construction, byte-equal determinism | bt-engine repo, `24c8765` |
| 2026-12-13 | Can the plychart analyses become tested kernels? | num-timeseries built (ACF/PACF via Durbin-Levinson, Hurst, GARCH ML, Engle-Granger, Kalman) with recovery oracles | `num-timeseries` 0.1.0 published; plychart adoption 0 after a real attempt (Schwert vs fixed-1 ADF lag flips a test; GARCH API mismatch; no Hurst analysis) | num-kit `6aa3256`, branch `adopt/num-timeseries` |
| 2026-12-12 | Do the distribution helpers have a plychart consumer, and is the old math right? | num-stats built with published-table oracles, then plychart's `inverse_normal_cdf`/`erf` differentialled | `num-stats` 0.1.0 published; the old `inverse_normal_cdf` mixed two Acklam coefficient sets (z = +0.487 where -1.645 is correct) - a REAL bug fixed at both sites | num-kit `7824d16`, plychart `fb6bc9e` |
| 2026-12-12 | Are the tick captures trustworthy? | bar-quality gate over 834 files / 53.4M rows | The trades family 629/629 QUARANTINED on duplicates; candles healthy. Root causes found in 4 recorders and fixed; 49.2M rows repaired; all gates healthy after | `docs/data-quality-report-2026-12-12.md`, `docs/q1-6-dedupe-and-repair.md` |
| 2026-12-12 | Can research inputs be immutable? | bar-store snapshots (content hash manifest) + a replay test | `bar-store-kit` 0.3.0: mutation refused with the first offender named; two studies on a real hl snapshot byte-identical | bar-store-kit `fcfa901` |
| 2026-12-12 | One storage format for time series? | Schema union over the inventory's assets, then the validated envelope format | `bar-store-kit` 0.1.0 adopted by trading-kit on 199 candle files; strict validation immediately refused 2 tape families (the quality worklist) | bar-store-kit repo |
| 2026-12-12 | What data assets exist? | Repo reads across trade-tester, marketdata-kit, feed-server, ledger-pg, plychart | 49 assets, 12 external sources; 32 had no freshness check; the 46G Polymarket tape and a watchdog writer-mapping bug flagged | `docs/quant-data-inventory.md` |
| 2026-12-11 | What can the estate actually execute today? | Full read of trade-tester's executors, wallets, and limits (140 citations) | One real-money signer (HL API wallet); carry always armed; a dead HALT path; a kill drill missing the executors; a stale tracked signer copy. All four fixed after | `docs/execution-boundary.md` |
| 2026-12-08 | Where does the estate duplicate text processing? | 11-class family sweep with confirm-reads | 16 hand impls (escape x9, truncate x4 incl. a LATENT PANIC, percent x3, slugify x2) -> `text-kit` 0.1.0 and 7 consumers migrated; the panic fixed | `docs/algo-survey-2026-12-04.md`, text-kit repo |
| 2026-12-05 | Same, quantitative kernels | Numeric sweep of the long tail | plychart's 3 verbatim Gauss-Jordan copies -> num-linalg; the A0 P1 leftover closed | `docs/algo-survey-2026-12-04.md` |
| 2026-12-12 | Is the research compute split real? | `research-submit.sh` end to end on hosting01 | Remote run 52s, fetched, output confirmed; split rule documented | `docs/research-vm.md`, `5096387` |

## Open questions

- The binance-1s tape's real capture gaps: migrate consumers to the 143 healthy parts or keep one gappy tape? (owner)
- Miri scoping for ferro-server: exclude it or budget the minutes? (owner, TD filed)
- Playwright E2E hardening in ferro: 32/64 passing after the pipeline fixes.
- Coverage in ferro: TD-035, review 2027-01-31.
