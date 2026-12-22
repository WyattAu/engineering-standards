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
| `aead-kit` | - | keymoat | |
| `analytics-kit` | - | analytics-kit | |
| `aof-kit` | - | keymoat | |
| `archive-kit` | - | archive-kit | |
| `archive-macros` | - | archive-kit | |
| `bizkit` | - | bizkit | |
| `crawlkit-plugin-sdk` | L0 | crawlkit | |
| `estate-http-kit` | - | http-kit | |
| `exec-compat` | - | executor-kit | |
| `exec-macros` | - | executor-kit | |
| `exec-ops` | - | executor-kit | |
| `exec-tls` | - | executor-kit | |
| `factors-kit` | - | factors-kit | |
| `feed-server` | - | uring-http-kit | |
| `hlc-kit` | - | keymoat | |
| `keymoat-cli` | - | keymoat | |
| `keymoat-daemon` | - | keymoat | |
| `leptos-capital-markers` | L3 | leptos-capital-markers | |
| `leptos-crypto-ws` | L3 | leptos-crypto-ws | |
| `leptos-derive` | L0 | leptos-macro | |
| `leptos-macros` | L0 | leptos-macro | |
| `leptos-map-search` | L3 | leptos-map-search | |
| `leptos-sparkline` | L3 | leptos-sparkline | |
| `leptos-stale-indicator` | L3 | leptos-stale-indicator | |
| `num-timeseries` | L0 | num-kit | |
| `obs-queue` | - | obs-kit | |
| `omni-block` | - | os-core | |
| `omni-cap` | - | os-core | |
| `omni-heap` | - | os-core | |
| `omni-io` | - | os-core | |
| `omni-md` | - | os-core | |
| `omni-md-server` | - | os-core | |
| `omni-ring` | - | os-core | |
| `omni-sbe` | - | os-core | |
| `omni-task` | - | os-core | |
| `omni-tick` | L1 | os-core | |
| `orset-kit` | - | keymoat | |
| `otpauth-kit` | - | keymoat | |
| `paper-kit` | - | keymoat | |
| `pipe-mpmc` | - | pipe-kit | |
| `ply-viz` | L1 | plychart | |
| `plycharts` | L1 | plychart | |
| `plycompute` | L1 | plychart | |
| `polyfont-cli` | L3 | polyfont | |
| `polyfont-config` | L1 | polyfont | |
| `polyfont-core` | L0 | polyfont | |
| `polyfont-fonts` | L0 | polyfont | |
| `polyfont-lsp` | L3 | polyfont | |
| `polyfont-parse` | L1 | polyfont | |
| `polyfont-render` | L1 | polyfont | |
| `polyfont-scope` | L1 | polyfont | |
| `polyfont-themes` | L1 | polyfont | |
| `sat-kit` | - | sat-kit | |
| `secmem-kit` | - | keymoat | |
| `skillkit` | - | skillkit | |
| `sql-kit` | - | sql-kit | |
| `sqlite-btree` | L0 | uring-http-kit | |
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
| `tape-kit` | - | tape-kit | |
| `totp-kit` | - | keymoat | |
| `trendkit` | - | trendkit | |
| `uring-http` | L0 | uring-http-kit | |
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
