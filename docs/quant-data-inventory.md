# Quant data inventory (Q1-1)

Status: measured 2026-12-10 from the live trees. Owner: WyattAu estate ops.
Sprint: Q1-1 of `QUANT-WORKSHOP-ROADMAP.md` (data inventory and lineage).
Closure (same day): the freshness gaps for the highest-value market and
position tapes were wired and the 5 retirement candidates disposed -
see "Flags" for the mapping fix, thresholds and archive paths.

The registry below is a design read, not an assumption: every path was
listed, every JSONL schema was taken from its first record, every SQLite
schema from `.schema`, and every producer/consumer from `rg` over the
repo's code. Counts and sizes are from `find`, `du -sh` and `sqlite3` on
the day of measurement.

## Method and scope

- The trade-tester data plane is `/fast/trade-tester-data`; the repo's
  `data/` is a symlink to it (the fleet rule keeps volatile compute state
  on `/fast`). All trade-tester paths below are relative to that root.
- Repos read: `trade-tester`, `marketdata-kit`, `uring-http-kit`
  (`server/`, the feed-server), `ledger-pg`, `ledger-api`, `pay-kit`,
  `fx-kit`, `group-kit`, `plychart`, `latent-oracle-data`.
- Asset classes used below: **MARKET** (raw venue data), **DERIVED**
  (recomputable from other assets), **POSITION** (holds, claims, PnL),
  **BOOKS** (double-entry accounting), **NON-MARKET** (not quant data),
  **NO-STORAGE** (library, holds no data).
- `NONE` in the freshness column means no code path checks this asset's
  age before use. `PARTIAL` means one symbol or one daemon subset is
  checked, not the asset. `n/a` means the asset is not a feed (derived,
  event-driven, or in-memory).
- The freshness machinery is three scripts plus one contract:
  `tape_watchdog.py` (per-tape max age, kills hung writers),
  `tape_health.py` (mandatory-tape row windows, SEV3 alarm),
  `ops_watchdog.sh` (fast-path probes and the hourly timer), and the
  D-124 heartbeat contract (`heartbeat.py`, checked by `verify_fleet.py`).
- Scope excludes operational cursors and queues (`backfill-state.json`,
  `fetch-universe*`, `family-queue.json`, `holdout-*-state.json`): they
  are progress markers, not market, price or position data.

## Asset registry

One row per asset. Consumers are named by the script or crate that reads
the asset; `NONE` with a verdict means a retirement or archive candidate.

| repo | asset path/name | source | schema summary | cadence | freshness check | consumer | owner |
|---|---|---|---|---|---|---|---|
| trade-tester | `hl/candles-1h-{COIN}.jsonl` (194 files) | Hyperliquid REST candles (`hl-data` bin `hl_fetch`) | `{coin,t,o,h,l,c,v,n}`, 1h bars | daily refresh + backfill | PARTIAL: `ops_watchdog.sh` alerts when the BTC tape is >120 min stale; no other coin | 66 scripts (`candidate_gen*.py`, machines, `listing_watch.py`) | WyattAu (trade-tester ops) |
| trade-tester | `hl/funding-{COIN}.jsonl` (127 files) | Hyperliquid funding history (`hl_funding`) | `{coin,time,fundingRate}` | on-demand sweep | NONE | 36 scripts (`funding_scan.py`, `basis_scan.py`, machines) | WyattAu |
| trade-tester | `hl/ctxs-hourly2.jsonl` | Hyperliquid `/info` (`ctxs_recorder.py`) | `{t,coin,oi,mark,funding,dayVlm,prevClose}` | hourly | YES: `tape_watchdog.py` (4h), `tape_health.py` (3h) | 30 scripts (`oi_scan.py`, `candidate_gen7.py`, `basis_scan.py`) | WyattAu |
| trade-tester | `hl/depth-hourly.jsonl` | Hyperliquid book (`depth_recorder.py`) | `{t,coin,bid_px,bid_sz,ask_px,ask_sz,mid,imbalance,spread_bps}` | hourly | YES: `tape_health.py` (3h), `tape_watchdog.py` (4h, kill) | 4 scripts (`family_watcher.py`, `maker_research.py`) | WyattAu |
| trade-tester | `hl/xvenue-funding.jsonl` | Hyperliquid vs Binance funding (`xvenue_funding.py`) | `{t,coin,hl_daily,bn_daily,dislocation}` | hourly | YES: `tape_watchdog.py` (2h, kill), `tape_health.py` (3h) | 5 scripts (`xvenue_recorder.py`, `family_watcher.py`) | WyattAu |
| trade-tester | `hl/usdc-peg.jsonl` | Binance USDCUSDT (`peg_watch.py`) | `{t,symbol,price,level}` | daily-ish | YES: `tape_health.py` (30h), `tape_watchdog.py` (30h, kill) | `peg_watch.py`, `tape_health.py` | WyattAu |
| trade-tester | `hl/universe.jsonl` (179 rows) | Hyperliquid universe (`hl_fetch`) | `{coin,...}` universe snapshot | daily | NONE | `hl_record` (market selection) | WyattAu |
| trade-tester | `hl/record/l2-{COIN}-{YYYYMMDD}.jsonl` (656 files) | Hyperliquid WS `l2Book` (`hl_record`) | `{coin,levels:[[{n,px,sz},...],...],time}` | continuous, daily files | YES: `tape_watchdog.py` (2h, family) | `hl_loop_battery.py`, `hl_harvest_sim.py` | WyattAu |
| trade-tester | `hl/record/trades-{COIN}-{YYYYMMDD}.jsonl` (605 files, zstd after 48h) | Hyperliquid WS `trades` (`hl_record`) | `{coin,hash,px,side,sz,tid,time,users}` | continuous, daily files | YES: `tape_watchdog.py` (2h, family); fast-path `ops_watchdog.sh` on BTC (>120 min kills the writer) | 3 scripts (`trades_flow.py`, `hl_loop_battery.py`, `venue_lag_map.py`) | WyattAu |
| trade-tester | `hl/*-paper.json` (65 files) | `PaperMachine` state | open positions, ownership stamps, equity | per cycle | PARTIAL: D-124 heartbeats for 4 named daemons in `verify_fleet.py`; not per machine | `paper_machine.py`, `gate_status`, referee | WyattAu |
| trade-tester | `hl/*-journal.jsonl` (48 files) | `PaperMachine` journal | trade rows (open, settle, PnL) | per event | NONE | machines, referee, `gate_register.py` | WyattAu |
| trade-tester | `updown/pm-book.jsonl` + `.zst` rotations (233 files, 46G dir) | Polymarket CLOB WS (`updown_recorder.py`) | `{rcv,msg{market,price_changes:[{asset_id,price,size,...}]}}` | continuous, daily rotation | YES: `tape_watchdog.py` (1h, kill); writer heartbeat | 28 scripts (`updown_duel.py`, `updown_firstlook.py`, `updown_maker_sim3.py`) | WyattAu |
| trade-tester | `updown/binance-1s.jsonl` | Binance WS 1s klines | `{E,t,o,c,h,l,v,x}` | continuous | YES: `tape_watchdog.py` (1h, kill) | updown scripts | WyattAu |
| trade-tester | `updown/mids-cache.npz` + `.offset` | `build_mids_cache.py` | derived mid array + byte offset | incremental | NONE | `consistency_from_cache.py` | WyattAu |
| trade-tester | `updown/paper-journal.jsonl` | paper quoter | quote and fill rows | per run | NONE; existence only in `verify_fleet.py` | `paper_quoter.py`, `reconcile.py`, `paper_ledger.py` | WyattAu |
| trade-tester | `pm/market-census.jsonl` | Polymarket gamma API (`pm_census.py`) | `{date,id,question,category,vol24hr,liquidity}` | daily | NONE | `opportunities.py` | WyattAu |
| trade-tester | `pm/barrier-series.jsonl` | `barrier_scan.py` | `{date,id,coin,K,days,spot,mkt,gbm30,gbm7,signal}` | daily | NONE | `barrier_scan.py` | WyattAu |
| trade-tester | `pm/regime-series.jsonl` | `pm_census.py` | regime rows | daily | NONE | `opportunities.py` | WyattAu |
| trade-tester | `binance/BTCUSDT-1d.jsonl` | Binance REST (`fetch_btc_daily.py`) | `{t,o,h,l,c,v}`, 2017-08 to now | daily | YES: `tape_watchdog.py` (30h) | 4 scripts (`gen_onchain_families.py`, `strategy_db.py`) | WyattAu |
| trade-tester | `binance/BTCUSDT-1h.jsonl`, `binance/ETHUSDT-1h.jsonl` | Binance REST (producer not in repo) | 1h candles, frozen 2026-11-22 | one-shot capture | n/a: archived 2026-12-10 (`data/archive/retired-2026-12-10/binance/`) | NONE: retirement candidate (no reference anywhere in code or docs) | WyattAu |
| trade-tester | `xvenue/{BTC,ETH,SOL,XRP,DOGE}.jsonl` | Hyperliquid + Binance (`xvenue_recorder.py`) | `{t,hl_px,bn_px,basis_bps}` | continuous (2s loop) | YES: `tape_watchdog.py` (1h, family, kill) | `gen_xvenue_families.py` | WyattAu |
| trade-tester | `derivs/{BTC,ETH,SOL}.jsonl` | Binance futures (`derivs_recorder.py`) | `{t,oi,lsr,tsr,funding}` (NaN gaps) | hourly | YES: `tape_watchdog.py` (4h, family, kill) | `crowding_detector.py` | WyattAu |
| trade-tester | `sentiment/fear-greed.jsonl` | alternative.me (`sentiment_recorder.py`) | `{t,value,class}` | daily source, 1h poll | YES: `tape_health.py` (30h, source-paced) | 11 scripts (`gen_sentiment_families.py`, `regime.py`) | WyattAu |
| trade-tester | `sentiment/stables-all.jsonl` | DefiLlama stablecoins (`stableflow_recorder.py`) | `{t,mcap}` | daily source, 4h poll | YES: `tape_health.py` (30h, source-paced) | 11 scripts (`gen_stableflow_families.py`) | WyattAu |
| trade-tester | `sentiment/defi-tvl.jsonl` | DefiLlama (`sentiment_recorder.py`) | `{t,tvl}` | daily source, 1h poll | YES: `tape_health.py` (30h, source-paced) | `gen_onchain_families.py` | WyattAu |
| trade-tester | `sentiment/usdt-mcap.jsonl` | DefiLlama (`stableflow_recorder.py`) | `{t,mcap}` | daily source, 4h poll | YES: `tape_health.py` (30h, source-paced) | `gen_stableflow_families.py` | WyattAu |
| trade-tester | `chainflow/tvl-{chain}.jsonl` (6 chains) + `rotation.jsonl` | DefiLlama (`chainflow_recorder.py`) | `{t,tvl}`; `{t,sol_eth,alt_l1}` | daily source, 4h poll | YES: `tape_health.py` (30h, source-paced family) | 4 scripts (`forge_review.py`, families) | WyattAu |
| trade-tester | `numerai/{train,validation,live}.parquet`, `features.json`, `predictions.csv`, `baseline-*` | Numerai tournament API | parquet feature/target matrices per era (ticker, date, features, target) | weekly | NONE | `numerai_weekly.py`, `numerai_submit.py` | WyattAu |
| trade-tester | `sports/books-tape.jsonl` (394k rows) | Polymarket CLOB WS (`sports_book_probe.py`) | `{rcv,msg{market,asset_id,timestamp,hash,book}}` | continuous, rotated | YES: `tape_watchdog.py` (4h, kill) | `weekly_round.py` | WyattAu |
| trade-tester | `sports/books.jsonl` (0 bytes) | declared probe output, never written (code writes `books-tape.jsonl`) | none | never | n/a: archived 2026-12-10 (`data/archive/retired-2026-12-10/sports/`) | NONE: RETIRE (empty, contradicted by the script's own `OUT`) | WyattAu |
| trade-tester | `entsoe/nl-da-prices.jsonl` | ENTSO-E day-ahead prices (producer absent) | `{t,px}` | hourly | n/a: archived 2026-12-10 (`data/archive/retired-2026-12-10/entsoe/`) | NONE: archive or retire (only a registry string in `strategy_db.py` cites it) | WyattAu |
| trade-tester | `analysis/*` (40 files, 360M) | derived by sweep and analysis scripts | heterogeneous JSON/JSONL (calibration, carry profile, conditioning, boards) | per sweep | n/a (derived, regenerable) | machines and boards via state files | WyattAu |
| trade-tester | `metrics/*.jsonl` (66 files) | `paper_machine.py` | `{t,settled,opened,open,ms}` | per pass | NONE | `strategy_runner.py` | WyattAu |
| trade-tester | `heartbeats/*.json` | every daemon (`heartbeat.py`, D-124) | `{ts,status}` | per loop | YES for a verified subset: `verify_fleet.py` (4 daemons), `ops_watchdog.sh` (agent_session) | `verify_fleet.py`, `ops_watchdog.sh` | WyattAu |
| trade-tester | `book/exposure.json` | `portfolio.py` claim/release | per-coin machine claims and caps | per claim | NONE | `marginal_contrib.py`, `vm_sync.sh` | WyattAu |
| trade-tester | `book/exposure.json.tmp.*` | atomic-write leftovers | none (0 bytes) | never | n/a: archived 2026-12-10 (`data/archive/retired-2026-12-10/book/`) | NONE: RETIRE (stale temp files) | WyattAu |
| trade-tester | `strategy-db.sqlite` (+ `.bak.1-7.zst`, `.pre-adr18`) | `strategy_db.py` research registry | `strategies`, `venues`, `findings`, `rounds`, `candidates(cid,family,coin,horizon,status,stat,fdr5,mean,n,...)` | per session | NONE; daily backup copy, no age probe | 47 scripts (`enumerate_strategies.py`, `research_loop.py`, `fdr_analysis.py`) | WyattAu |
| trade-tester | `mechanism-db.sqlite` | `mech_db.py` | `candidates` | per sweep | NONE | 8 scripts (`mech_fdr.py`, `promise_board.py`) | WyattAu |
| trade-tester | `results.db` | `build_results_db.py` | `market_scan`, `backtests`, `staleness`, `carry`, `polymarket`, `venues`, `stale_census`, `census_daily`, `fade_daily` | per run | NONE | `hl_loop_battery.py` | WyattAu |
| trade-tester | `state.db` (0 bytes) | unknown | none | never | n/a: archived 2026-12-10 (`data/archive/retired-2026-12-10/`) | NONE: RETIRE (empty, zero references in code) | WyattAu |
| trade-tester | `pnl-daily.jsonl` | `pnl_daily.py` | `{day,pnl,n,strats{}}` | daily | YES: `tape_watchdog.py` (30h, mtime probe) | `pnl_daily.py`, `ops_watchdog.sh` | WyattAu |
| trade-tester | `position-watchdog.jsonl` | `position_watchdog.py` | `{t,positions,alerts}` | 5 min | YES: `tape_health.py` (30h) | `ops_watchdog.sh` | WyattAu |
| trade-tester | `journal-checksums.txt` | `journal_checksums.py` | hash rows over the journals | per run | integrity only (`journal_checksums.py` via ops timer); no age check | `ops_watchdog.sh` | WyattAu |
| trade-tester | `alerts-log.txt`, `alert-state-*.json` | `ops_watchdog.sh` | alert text; transition state | per alert | n/a | ops digest | WyattAu |
| uring-http-kit (feed-server) | SQLite `app.db` | written by feed-server via API (`rusqlite`) | `users(id,username,created_at)`, `posts(id,user_id,body,created_at)`, `likes(user_id,post_id,created_at)` + 3 indexes | per request | NONE | feed-server HTTP endpoints (5). NON-MARKET (social feed, not quant) | WyattAu |
| ledger-pg | PostgreSQL: `ledger_state`, `ledger_entries`, `ledger_lines`, `ledger_reversals` | `ledger-api` `/postings`; `pay-kit` settlements | tenant-scoped double-entry: entries (id,date,period,memo,state,version,previous_hash,entry_hash,reverses), lines (account,side,amount_units,amount_scale,amount_currency), reversals lineage, closed_periods | per posting | integrity: `ledger-api` `/verify-chain` re-walks the hash chain; no age check (event-driven books) | `ledger-api` routes, `double-entry`, reports | WyattAu |
| plychart | `examples/demo/data.json` | hand-written fixture | `{ohlcv:[[ts,o,h,l,c,v],...]}` | static | NONE | `examples/demo/app.js` | WyattAu |
| plychart | OHLCV input contract (in-memory `CandleData`) | caller (trade-tester candles, argus) | timestamp, open, high, low, close, volume | per call | n/a (in-memory) | `plycompute` analyses (montecarlo, cointegration, factor, stress, liquidity, portfolio_backtest) | WyattAu |
| latent-oracle-data | `/home/wyatt/data/shards/*.shard` (47G), `/home/wyatt/data/runs` | Lichess PGN -> `lo-data shard` -> Stockfish labels | `LOSH` header (magic, version 1, record count) + 64-byte records: board nibbles, side, castling, ep, eval cp, 3 targets, wdl | per labeling run | NONE | latent-oracle trainer. NON-MARKET (chess training data, not quant) | WyattAu |

### No-storage repos (NO-STORAGE)

These hold no persisted data asset today; they are registered so the
next inventory does not re-open them:

| repo | what it is | data role |
|---|---|---|
| marketdata-kit | market-data adapters for argus (Binance, Hyperliquid, Polymarket, Alpaca) | live feed adapters only; the `binance-candles` bin writes JSONL to a caller-supplied path, no default |
| ledger-api | HTTP API over the accounting estate | stateless routes; the books live in ledger-pg |
| pay-kit | Stripe and GoCardless webhook verification to settled entries | stateless computation; settlement is posted to a ledger |
| fx-kit | IAS 21 revaluation with exact rational rates | stateless computation |
| group-kit | multi-entity consolidation and intercompany elimination | stateless computation over caller-supplied rows |

## Data sources

External feeds and APIs the estate pulls from. Rate limits are quoted
only where the repo records a measurement; "unknown" means not written
down in the repos read.

| source | what it provides | rate limits | where documented |
|---|---|---|---|
| Hyperliquid REST `api.hyperliquid.xyz/info` + WS `api.hyperliquid.xyz/ws` | universe, asset ctx (mark, funding, OI, 24h volume), 1h candles, funding history, L2 book, trades | 429 observed at ~43 of 60 candle fetches (D-173); no number recorded | `trade-tester/docs/decision-log.md`, `crates/hl-data`, `marketdata-kit/src/hl.rs` |
| Binance spot REST `api.binance.com` + WS `stream.binance.com` | klines (1s, 1h, 1d), trade stream | klines `limit` param; 429 backoff observed (D-173) | `marketdata-kit/src/binance.rs`, `scripts/fetch_btc_daily.py` |
| Binance futures `fapi.binance.com` | funding, OI, long/short ratio, taker ratio | unknown | `scripts/derivs_recorder.py` |
| Polymarket `gamma-api.polymarket.com`, `clob.polymarket.com`, `data-api.polymarket.com`, CLOB WS | market census, order books, price changes, trades (crypto and sports) | unknown | `marketdata-kit/src/polymarket.rs`, `scripts/updown_recorder.py`, `scripts/sports_book_probe.py` |
| Alpaca `data.alpaca.markets` (IEX feed) | US equity latest trades | key-gated; unknown | `marketdata-kit/src/alpaca.rs` |
| DefiLlama `api.llama.fi`, `stablecoins.llama.fi` | per-chain and aggregate TVL, stablecoin market cap | free tier; unknown | `scripts/chainflow_recorder.py`, `scripts/stableflow_recorder.py`, `scripts/sentiment_recorder.py` |
| alternative.me | Fear & Greed index | free | `scripts/sentiment_recorder.py` |
| ENTSO-E | NL day-ahead power prices | unknown; producer absent from the repo | `data/entsoe/nl-da-prices.jsonl` only |
| Numerai tournament | train/validation/live parquet, submission | weekly rounds | `scripts/numerai_weekly.py` |
| GitHub `api.github.com` | repo activity (commits_24h) | anonymous 60/hr (D-192) | `scripts/github_feed.py`, `scripts/github_mapping.py` |
| Ethereum RPC `eth.drpc.org` | on-chain reads | unknown | `scripts/*` |
| CoinGecko `api.coingecko.com` | prices | free tier; unknown | `scripts/*` |
| x402 | NONE FOUND: `rg -n x402` over the ten repos returned zero hits on 2026-12-10 | n/a | this document |

## Flags

### No freshness check (17 assets, down from 32)

`hl/funding-*` (on-demand sweep), `hl/universe.jsonl`, `hl/*-journal.jsonl`
(event-driven), `updown/mids-cache*` (derived), `updown/paper-journal`,
`pm/market-census`, `pm/barrier-series`, `pm/regime-series`, `numerai/*`,
`metrics/*`, `book/exposure.json`, `strategy-db.sqlite`,
`mechanism-db.sqlite`, `results.db`, `app.db` (feed-server),
`examples/demo/data.json` (plychart), and the latent-oracle shards.

Why these stay NONE: event-driven or append-on-change files (journals,
census, exposure, DBs) have no cadence a staleness probe can hold them
to without false-positives; they are covered by writer heartbeats
where a daemon owns them. Derived assets are regenerable. `numerai/*`
is weekly and `universe.jsonl` is a periodic snapshot - neither feeds a
live decision between runs.

Partial checks (a symbol or a daemon subset, not the asset):
`hl/candles-1h-*` (BTC only), `hl/*-paper.json` (4 named heartbeats),
`heartbeats/*` (5 names).

Kill-class checks (`tape_watchdog.py`: stale + writer alive -> kill,
supervisor relaunches): `hl/ctxs-hourly2` (4h), `hl/depth-hourly` (4h),
`hl/xvenue-funding` (2h), `hl/usdc-peg` (30h), `hl/record/l2-*` (2h
family), `hl/record/trades-*` (2h family), `updown/pm-book` (1h),
`updown/binance-1s` (1h), `xvenue/*` (1h family), `derivs/*` (4h
family), `sports/books-tape` (4h), `binance/BTCUSDT-1d` (30h),
`pnl-daily` (30h).

Alert-only checks (`tape_health.py`, SEV3, no kill): `hl/ctxs-hourly2`
(3h), `hl/depth-hourly` (3h), `hl/xvenue-funding` (3h),
`hl/usdc-peg` (30h), `position-watchdog` (30h), and the source-paced
series `sentiment/fear-greed` (30h), `sentiment/stables-all` (30h),
`sentiment/defi-tvl` (30h), `sentiment/usdt-mcap` (30h),
`chainflow/tvl-*` (30h).

### No consumer: retirement or archive candidates (5) - disposition

| asset | evidence | verdict | disposition |
|---|---|---|---|
| `binance/BTCUSDT-1h.jsonl`, `binance/ETHUSDT-1h.jsonl` | frozen 2026-11-22; zero references in code or docs | retire or move to a raw archive | ARCHIVED `data/archive/retired-2026-12-10/binance/` |
| `sports/books.jsonl` | 0 bytes; the probe writes `books-tape.jsonl` | retire | ARCHIVED `.../sports/`; probe docstring corrected |
| `entsoe/nl-da-prices.jsonl` | no producer in the repo; one registry string cites it | archive or retire | ARCHIVED `.../entsoe/`; `strategy_db.py` I22 registry line repointed |
| `book/exposure.json.tmp.*` | 0-byte atomic-write leftovers | delete | ARCHIVED `.../book/` (reversible; doc's delete verdict kept here) |
| `state.db` | 0 bytes; zero references | delete | ARCHIVED `.../` (reversible; doc's delete verdict kept here) |

Archive root: `/fast/trade-tester-data/archive/retired-2026-12-10/`
(with a README mapping every item back to its original path). Nothing
was deleted; restore is a `mv`.

### Other findings

- The largest tape family (`updown`, 46G of Polymarket book rotations)
  now has a tape-age check (`tape_watchdog.py`, 1h, kill-class) on top
  of the writer heartbeat; the retention audit's 12G pathological
  snapshot is a separate pending human call.
- `hl/record` (17G of L2 books and trades) is now checked as a family
  at 2h (the D-363 wedged-ws threshold), not just the BTC trades file.
- The `x402` surface named in the sprint prompt does not exist in these
  repos; the only Uniswap code is the AMM math in `trade-tester/crates/amm-core`
  (v2/v3 invariant math), not a live venue connector.
- `feed-server` serves a social feed (users, posts, likes) from SQLite,
  and `latent-oracle-data` holds chess training shards: both are listed
  and classified NON-MARKET, not counted as quant assets.
- The books (`ledger-pg`) are the only asset with a tamper-evident chain
  and a re-walk endpoint; they have no staleness concept because they
  are event-driven, not a feed.
- Watchdog registry mismatch - FIXED 2026-12-10: `tape_watchdog.py`
  named `xvenue_recorder.py` as the writer of `hl/xvenue-funding.jsonl`,
  but the actual writer is `xvenue_funding.py` (its `OUT`). Every
  registry entry was re-mapped to the process that appends to its tape,
  and `tests/test_tape_watchdog.py` pins the mapping against a fixture
  ps table so a wrong pattern fails the suite, not a live tape. The
  same audit found `fear-greed.jsonl` mapped to a non-existent
  `fear_greed` process and `stables-all` on a 5.5h window for a
  source-paced daily series - both moved to alert-only `tape_health.py`
  (30h), where a kill cannot murder a healthy recorder during normal
  upstream lag.
