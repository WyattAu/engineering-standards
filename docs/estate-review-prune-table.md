# Prune table: zero-consumer published crates (estate-review input)

> Generated 2026-12-17 from estate-audit adoption telemetry (offline
> cache; dev-tree Cargo.lock scan, 286 repos).
> Status: INPUT for the owner disposition pass - nothing here is
> decided. Per ADR-0040 every row resolves to: name a consumer, earn
> `core`, or enter the dormant pipeline.

## Method caveat

Adoption = a dev-tree Cargo.lock depending on the crate. Consumers
outside the dev tree (private products, external dependents) are
invisible to this scan - verify before any removal. 214 of 324
published crates have at least one dev-tree consumer (ratio
0.66); the table lists the other 110.

## The table (110 crates)

| crate | tier | repo | disposition (owner) |
|---|---|---|---|
| `aead-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `analytics-kit` | - | analytics-kit | repo active (support): keep, name a consumer by next review |
| `aof-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `archive-kit` | - | archive-kit | repo active (support): keep, name a consumer by next review |
| `archive-macros` | - | archive-kit | repo active (support): keep, name a consumer by next review |
| `bizkit` | - | bizkit | repo active (support): keep, name a consumer by next review |
| `crawlkit-plugin-sdk` | L0 | crawlkit | |
| `estate-http-kit` | - | http-kit | repo active (support): keep, name a consumer by next review |
| `exec-compat` | - | executor-kit | repo active (support): keep, name a consumer by next review |
| `exec-macros` | - | executor-kit | repo active (support): keep, name a consumer by next review |
| `exec-ops` | - | executor-kit | repo active (support): keep, name a consumer by next review |
| `exec-tls` | - | executor-kit | repo active (support): keep, name a consumer by next review |
| `factors-kit` | - | factors-kit | repo active (support): keep, name a consumer by next review |
| `feed-server` | - | uring-http-kit | repo active (support): keep, name a consumer by next review |
| `hlc-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `keymoat-cli` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `keymoat-daemon` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `leptos-capital-markers` | L3 | leptos-capital-markers | repo active (support): keep, name a consumer by next review |
| `leptos-crypto-ws` | L3 | leptos-crypto-ws | repo active (support): keep, name a consumer by next review |
| `leptos-derive` | L0 | leptos-macro | repo active (support): keep, name a consumer by next review |
| `leptos-macros` | L0 | leptos-macro | repo active (support): keep, name a consumer by next review |
| `leptos-map-search` | L3 | leptos-map-search | repo active (support): keep, name a consumer by next review |
| `leptos-sparkline` | L3 | leptos-sparkline | repo active (support): keep, name a consumer by next review |
| `leptos-stale-indicator` | L3 | leptos-stale-indicator | repo active (support): keep, name a consumer by next review |
| `num-timeseries` | L0 | num-kit | repo active (support): keep, name a consumer by next review |
| `obs-queue` | - | obs-kit | repo active (support): keep, name a consumer by next review |
| `omni-block` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-cap` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-heap` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-io` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-md` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-md-server` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-ring` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-sbe` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-task` | - | os-core | repo active (support): keep, name a consumer by next review |
| `omni-tick` | L1 | os-core | repo active (support): keep, name a consumer by next review |
| `orset-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `otpauth-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `paper-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `pipe-mpmc` | - | pipe-kit | repo active (support): keep, name a consumer by next review |
| `ply-viz` | L1 | plychart | repo active (support): keep, name a consumer by next review |
| `plycharts` | L1 | plychart | repo active (support): keep, name a consumer by next review |
| `plycompute` | L1 | plychart | repo active (support): keep, name a consumer by next review |
| `polyfont-cli` | L3 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-config` | L1 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-core` | L0 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-fonts` | L0 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-lsp` | L3 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-parse` | L1 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-render` | L1 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-scope` | L1 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `polyfont-themes` | L1 | polyfont | dormant pipeline (repo dormant; yank-and-archive candidate) |
| `sat-kit` | - | sat-kit | repo active (support): keep, name a consumer by next review |
| `secmem-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `skillkit` | - | skillkit | repo active (support): keep, name a consumer by next review |
| `sql-kit` | - | sql-kit | repo active (support): keep, name a consumer by next review |
| `sqlite-btree` | L0 | uring-http-kit | repo active (support): keep, name a consumer by next review |
| `suture-cli` | L3 | suture | |
| `suture-common` | L0 | suture | |
| `suture-connector-airtable` | L3 | suture | |
| `suture-connector-notion` | L3 | suture | |
| `suture-core` | L1 | suture | |
| `suture-daemon` | L3 | suture | |
| `suture-driver` | L1 | suture | |
| `suture-driver-csv` | L1 | suture | |
| `suture-driver-docx` | L1 | suture | |
| `suture-driver-example` | L1 | suture | |
| `suture-driver-feed` | L1 | suture | |
| `suture-driver-html` | L1 | suture | |
| `suture-driver-ical` | L1 | suture | |
| `suture-driver-image` | L1 | suture | |
| `suture-driver-json` | L1 | suture | |
| `suture-driver-markdown` | L1 | suture | |
| `suture-driver-otio` | L1 | suture | |
| `suture-driver-pdf` | L1 | suture | |
| `suture-driver-pptx` | L1 | suture | |
| `suture-driver-sql` | L1 | suture | |
| `suture-driver-svg` | L1 | suture | |
| `suture-driver-toml` | L1 | suture | |
| `suture-driver-xlsx` | L1 | suture | |
| `suture-driver-xml` | L1 | suture | |
| `suture-driver-yaml` | L1 | suture | |
| `suture-git-bridge` | L1 | suture | |
| `suture-hub` | L3 | suture | |
| `suture-lsp` | L3 | suture | |
| `suture-merge` | L1 | suture | |
| `suture-ooxml` | L1 | suture | |
| `suture-platform` | L3 | suture | |
| `suture-plugin-sdk` | L0 | suture | |
| `suture-protocol` | L1 | suture | |
| `suture-raft` | L1 | suture | |
| `suture-s3` | L2 | suture | |
| `suture-tui` | L3 | suture | |
| `suture-vfs` | L3 | suture | |
| `suture-wasm-plugin` | L1 | suture | |
| `tape-kit` | - | tape-kit | repo active (support): keep, name a consumer by next review |
| `totp-kit` | - | keymoat | repo active (support): keep, name a consumer by next review |
| `trendkit` | - | trendkit | repo active (support): keep, name a consumer by next review |
| `uring-http` | L0 | uring-http-kit | repo active (support): keep, name a consumer by next review |
| `vane-client-sdk` | L1 | vane | |
| `vane-control` | L2 | vane | |
| `vane-filters` | L2 | vane | |
| `vane-kernel` | L1 | vane | |
| `vane-observe` | L0 | vane | |
| `vane-plugins` | L1 | vane | |
| `vane-proto` | L1 | vane | |
| `vane-proxy` | L3 | vane | |
| `vane-router` | L1 | vane | |
| `vane-shm` | L1 | vane | |
| `vane-tls` | L1 | vane | |

## Disposition protocol

1. **Consumer exists off-scan** → record it in CONSUMERS or the
   manifest; the row leaves the table.
2. **Consumer plausible and cheap** (a suite wiring it) → file the
   consumer, keep `support`.
3. **No consumer, no plan** → dormant pipeline (ADR-0040): last review
   date, revisit quarter, or yank-and-archive.
Decided per repo; batch-fixing blind is refused (estate.yml header).
