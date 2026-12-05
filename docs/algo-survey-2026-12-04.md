# A0 extension: semantic redundancy sweep (2026-12-04)

Status: complete 2026-12-04 · Method: the A0 method (grep signatures,
confirm every hit with a plus/minus 10-line read) over 162 in-scope
repos - the long tail A0's ten classes did not hunt. Three sweeps:
numeric/statistical, infrastructure patterns, encoding/parsing/string
algorithms. Excluded: all kit repos, engineering-standards, and every
repo with an A0-verified verdict.

## Headline

Zero new byte-level waste (M-14 already proved that), but **real
algorithmic duplication exists outside the A0 classes** - and the
biggest blocker is discoverability, not absence: three estates kits
were missed by their own consumers because the repo name does not
match the crate name.

## Name-map hazard (root cause, fix first)

| Repo (local) | Crate it publishes | Missed by |
|---|---|---|
| `graceful` | `shutdown-kit` | 6 services hand-rolled the same axum-example signal handler |
| `ratelimit` | `throttle-kit` | Tachyon built a full TokenBucket + Redis + tower layer |
| `cachekit` | `cache-pal` | Tachyon hand-rolled LRU x4 in-repo |
| `crypto-primitives` | base64/hex canonical impls | 4 hand-rolled base64 dups, 2 hand hex |

Fix: add a repo-name to crate-name table to engineering-standards
(estate.yml notes or a dedicated map section) and reference it from
the audit's adoption section (O-4).

## Confirmed duplication (absorb candidates)

| Class | Sites | Absorbs into | Effort |
|---|---|---|---|
| shutdown signal handler | 6 repos (argus, aperture-vault, combat-robot, healthkit example, eventbusd, flagsd, deploy-webhook-rs) | `shutdown-kit` (graceful; already consumed by axum-stack/hosting-api) | low - highest count, lowest effort |
| matrix_inverse verbatim x3 + 3x3 solve | plychart factor.rs:155, cointegration.rs:94, svi.rs:93 (A0's P1, still live) | `num-linalg::inverse` / `solve` (published, kani-verified) | low - drop-in |
| base64 hand-rolls | kestrel-core:358, chisel-doc export:346, chisel-doc xtask:85, contact-miner:655 | `crypto-primitives` (estate canonical) or the base64 crate | low-medium |
| civil-date (Hinnant days_from_civil) x3 | formula-lang date.rs:28, skygauge sg-ingest date.rs:5, chisel-doc formcalc.rs:1835 | one const-fn micro-crate; epoch offsets stay local (Excel-1900 / UTC / FormCalc-1900) | medium |
| Tachyon humanization sprawl | 6 impls in one repo (+1 staging copy) | humansize/humantime crates + one util module | low |
| Kahn topo for formula graphs x3 | sheet-core graph.rs:159 + sheet-engine workbook.rs:76, engine.rs:325 | consolidate across the 2 repos (successor relationship) | medium |
| backoff x2 | kestrel-engine supervisor.rs:57, kestrel-sync outbox_service.rs:62 | `loop-retry` + a deterministic-jitter feature | medium (feature addition) |
| rate limiting | Tachyon server/middleware/rate_limit.rs:88 (TokenBucket + DashMap + Redis + tower) | `throttle-kit` (ratelimit) | medium-high (Redis backend port) |
| Pearson r inlined twice in-repo | skygauge analyses.rs:240 vs :129 | call the existing fn (intra-repo) | trivial |

## Justified (documented, do not absorb)

- peregrine window.rs EMA: bespoke control-loop tuning.
- healthkit histogram: Prometheus exposition format.
- mailkit base64: documented dep-light rationale + RFC 2045 MIME
  folding (the fold could move to crypto-primitives later).
- keymoat hex: byte-index diagnostics are the feature.
- formula-lang glob: Excel tilde-escape semantics; polyfont-scope:
  dot-segment scopes, not glob.
- union-find x3 (mailkit JWZ threading, skygauge farm clustering,
  chisel-doc run merge): ~20 lines each, algorithm-internal.
- ldir epoch-LRU, kestrel chrono wrappers, ldir SMIL timecode.

## Kit-gap signals (3+ independent implementations)

1. Sync LRU/eviction policy: Tachyon x4 + ldir x2 hand-roll what
   cache-pal covers only via async Moka config.
2. Civil-date conversion: 3 repos, 3 epoch variants of one algorithm.
3. Wildcard/glob matching: 4 across 3 repos (2 are x-only wildcards).
4. Formula-graph topo: 3 across the sheet-core/sheet-engine pair.

Clean classes (zero hand-rolls found): circuit breaker (dogfooding),
pools (poolkit), idempotency (kit), debounce, timeout, backpressure,
env/CIDR parsing. The dogfooding pattern works where names match.

## Worklist (ranked)

1. Shutdown-kit swap across 6 services (mechanical, highest count).
2. Plychart matrix_inverse x3 -> num-linalg (A0 P1 closes; drop-in).
3. Repo-to-crate name map + audit integration (prevents recurrence).
4. Base64 dups x4 -> crypto-primitives/base64 crate.
5. Tachyon humanization -> crates + one util module.
6. Skygauge intra-repo Pearson dedupe (trivial).
7. Civil-date micro-crate (new, small, const-fn).
8. Sheet topo consolidation (needs the successor relationship read).
9. Loop-retry deterministic-jitter feature + kestrel migration.
10. Throttle-kit Redis backend port (largest; only if Tachyon's
    middleware is load-bearing).

## text-kit shipped (2026-12-05)

The text/web sweep's kit gap closed: `text-kit` v0.1.0
(github.com/WyattAu/text-kit, crate `text-kit` on crates.io) absorbs the
16 escape/unescape/percent/slug/truncate duplicates across 5+ repos,
including the latent panic class (byte-slicing multibyte strings).
Totality is kani-verified (P1-P4, cargo-kani 0.67.0) and the replaced
originals' exact outputs are pinned in tests/edges.rs (docs-compiler
3-entity escape + route percent-decode, docs-pipeline 4/5-entity escape
+ decode list, polyfont/shroom-theme slug fold). Behavior notes: strict
decode policy (`None`, never passthrough; lossy callers wrap with
`unwrap_or_else`), apostrophe flavors `&#39;` (HTML) / `&apos;` (XML).
Consumer migrations (docs-compiler, docs-pipeline, polyfont,
shroom-theme, audiobook) are next on this sweep's worklist.

## Second-wave classes (2026-12-05, same method)

Four more class families swept the same 162-repo scope: text/web,
validation/checksum, time/calendar, file-format/system-crypto.

| Class family | Verdict | Highlights |
|---|---|---|
| text/web | RICHEST: 16+ hand impls | HTML/XML escape x9 across 5 repos; truncate-with-ellipsis x4 incl. a LATENT PANIC (docs-compiler seo.rs:260 slices past char boundary on multibyte); percent x3 with one incomplete encoder; slugify x2. Kit gap: a `text-kit` (escape/unescape, percent, slugify, boundary-safe truncate) collapses all of it |
| validation/checksum | CLEAN | zero hand-rolled validators; validkit dogfooding works. Small: blobkit bucket check -> validkit::BucketName; extend validkit::ObjectKey with blobkit's stricter rules; oauth-toolkit ct_eq -> subtle (done, ff702b0) |
| time/calendar | CLEAN | all wall-clock work routes through std/chrono; sole dup is intra-repo (audiobook-core sidecar/probe h-m-s split, trivial) |
| file-format/system | CLEAN | pid-manager canonical; zero dangerous crypto hand-rolls; oauth-toolkit ct_eq -> subtle done |

Execution state: worklist 1, 2, 4, 6 in migration; 3 done (audit
telemetry landed, 1db6a77 - it now reports 15 name-mismatch pairs);
5, 9 in migration. 7, 8, 10 pending (7 unblocked by the text-kit
truncate landing).

## Third-wave classes (2026-12-05, same method, 4 sweeps)

Protocol/web (113 repos), collections/sampling, serialization-layout
+ write patterns (67 repos), domain-leaf (112 repos).

| Class family | Verdict | Highlights |
|---|---|---|
| protocol/web | NEARLY CLEAN | one real dup: api-types hand-rolls the pagination envelope paginate already ships (wire-identical; re-export closes it). Zero hand XFF chains, header maps, negotiation, socket parsing estate-wide |
| collections/sampling | CLEAN | zero kit-gaps; every confirmed hit is justified single-use std idiom (honest caveat: verdict holds over the swept set) |
| serialization/write patterns | INVERSE FINDING - the strongest of the extended hunt | the temp+rename pattern is MISSING, not duplicated: 5 sites across 4 repos do plain fs::write where crash-safety is warranted, including TWO tamper-evidence chains (mcp-sentinel, dissect-evidence) that corrupt on crash, plus silently-swallowed persist errors in hosting-api (passkeys, jobs). Zero fsync anywhere in scope. Fix: `atomic-write` crate (temp+fsync+rename, Result-returning, error-swallow forbidden), 6 adopt sites |
| domain-leaf | RECLASSIFIED after design read | double-entry/src/money.rs:121 is NOT duplication: deliberate, documented divergence (money.rs:297-299: decimal-money does decimal arithmetic for tax rates; a ledger wants integers). Amount{units,scale,rounded_to} is Copy with a one-rounding-only policy as state; decimal-money's CurrencyAmount is 96-bit non-Copy. XBT semantics contradict (double-entry minor_unit=None; money BTC=8dp) - one domain would lose tested semantics. Only 17 fiat codes overlap, in incompatible shapes. Verdict: domain-specific representation, divergence documented in-module (ledger.rs:502 refusal asserted). invoice-kit baseline green 38/38, untouched |

Execution state (second wave): text-kit 0.1.0 shipped + 7 consumers
migrated (docs-compiler panic FIXED, docs-core slugify kept for URL
stability, docs-pipeline partial-encode kept for Figma compat,
polyfont unbroken, shroom-theme + audiobook x2 migrated); atomic-write
crate + 6-site migration in flight; double-entry absorb in flight
(design-read gated - stops if semantics mismatch); api-types/paginate
+ nightjar/heck in flight. text-kit backlog: Unicode slugify,
byte-budget truncate variant, lossy unescape.
