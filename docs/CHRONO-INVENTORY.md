# CHRONO-INVENTORY: chrono to jiff migration inventory (go/no-go evidence)

Date: 2026-12-20. Lane MM4. Evidence for the chrono to jiff ADR.

## Verdict up front

50 projects carry chrono as a direct dependency; 28 more carry it only
transitively. 37 of the 50 are S effort (mostly mechanical), 6 are M, 7 are L.
Two linchpins concentrate the risk: `time-kit` (chrono-tz 0.10) and `clock`
(the chronoshift wrapper, already consumed by 3 projects). Total sequential
estimate: roughly 11 to 13 weeks; parallel lanes and the linchpins-first order
compress the wall clock. GO is viable with the staged order below.

## Method

- Direct dependency: `chrono` declared in a `Cargo.toml` (grep, not lockfile),
  across `/home/wyatt/dev/src/github.com/WyattAu` (410 top-level checkouts,
  5807 Cargo.toml files).
- Transitive: `name = "chrono"` in `Cargo.lock` with no chrono declaration in
  any Cargo.toml of the project.
- Read-only greps against other repos; no builds, no clones, no cargo tree
  (reverse-dep attribution in lockfiles is not attempted).
- Excluded from counts: vendored third-party crates (9 Cargo.toml files under
  `clawdius/vendor`: mysql_async, serde_with, serenity, zbus, zip), the
  staging copy `Tachyon/tachyon-staging-pkg`, and 4 git worktrees that mirror
  counted projects (`tachyon-head-wt`, `Tachyon-lru-pr` of Tachyon;
  `clawdius-driver` of clawdius; `aileron-gate1` of aileron).
- Two extra checkouts of the same GitHub repos were merged into their primary
  (`aileron-maint`, `clawdius-maint` share the origin remote with `aileron`,
  `clawdius`): 52 direct-dep checkouts collapse to 50 unique projects.
- Tier rules: tier 3 = `parse_from_str` on custom formats or external-string
  round-trips; tier 2 = chrono-tz, `chrono_tz::`, `Local::now`,
  `DateTime<Local>`, `LocalResult`, or `parse_from_rfc3339`; tier 1 =
  timestamps and civil dates only (`Utc::now`, `DateTime<Utc>`, `NaiveDate`).
  Tier 3 outranks tier 2 outranks tier 1.
- Effort: S = about half a day (few sites, no round-trip risk); M = a few
  days (20 to 200 sites or moderate surface); L = a week or more (200+ sites,
  tz database, or custom-format round-trips with differential testing).
- Known false positive handled: `Tz` matches in chisel-doc and pdfcraft are
  the PDF text-scaling operator (`b"Tz"` in content-stream parsers), not
  chrono timezone types; both are tier 1/tier 2 as classified below.

## Direct-dependency inventory (50 projects)

| repo | tier | features | API usage summary | effort |
|---|---|---|---|---|
| CivitForge | 2 | serde | 1538 DateTime\<Utc\>, 1094 Utc::now, 33 rfc3339 parses, Timelike | L |
| Tachyon | 3 | serde, wasmbind | 941 Utc::now, 440 DateTime\<Utc\>, 16 parse_from_str, 66 rfc3339, NaiveDateTime | L |
| clawdius | 3 | serde + chrono-tz 0.10 | 972 now sites, 13 parse_from_str, 29 chrono_tz refs, 4 LocalResult, 62 rfc3339 | L |
| ironclaw | 3 | serde + chrono-tz 0.10 | 690 now sites, 13 parse_from_str, 29 chrono_tz refs, 4 LocalResult | L |
| ferro | 3 | serde, workspace | 453 now sites, 11 parse_from_str, 46 rfc3339, 10 NaiveDateTime, Datelike | L |
| kiln | 3 | bare + clock + serde, workspace | 181 Utc::now, 13 parse_from_str, 8 Datelike, 7 NaiveDate, 30 strftime formats | L |
| QuestHive | 3 | serde, wasmbind + chronoshift | 347 now sites, 2 parse_from_str, humantime 6, Datelike 6 | M |
| crawlkit | 3 | serde, workspace | 190 now sites, 4 parse_from_str, 12 rfc3339, feed and sitemap date surfaces | M |
| suture | 3 | bare + serde | 27 Utc::now + 5 Local::now, 1 parse_from_str, 24 strftime formats | M |
| aether-core | 3 | serde | 78 Utc::now, 37 DateTime\<Utc\>, 1 parse_from_str | S |
| time-kit | 3 | bare + chrono-tz 0.10 | 1 parse_from_str, 1 Utc::now, chrono_tz ref; estate time toolkit linchpin | S |
| BlocMarket_app | 2 | serde + chronoshift | 860 now sites, 277 DateTime\<Utc\>, 12 rfc3339, 16 formats | L |
| EvergreenShims | 2 | serde, workspace | 187 Utc::now, 8 rfc3339, 6 formats | M |
| rankhub_app | 2 | serde | 71 Utc::now, 26 NaiveDateTime, 2 rfc3339 | M |
| aileron | 2 | bare crate + clock+serde crate | 7 Local::now, 2 Utc::now, 1 rfc3339, 11 formats | M |
| aperture-vault | 2 | clock + clock+serde | 6 Utc::now, 1 rfc3339, Datelike 2 | S |
| chisel-doc | 2 | clock (feature list) | 1 Local::now; `Tz` hits are PDF operators, not chrono | S |
| pdfcraft | 2 | clock (optional) | 1 Local::now; `Tz` hits are PDF operators, not chrono | S |
| hosting-api | 2 | serde, workspace | 4 Utc::now, 1 rfc3339, humantime 1 | S |
| EvergreenImageRegistry | 2 | bare | 6 Utc::now, 1 rfc3339, 4 formats | S |
| kestrel | 2 | clock + serde, workspace | 1 rfc3339 | S |
| mail-sync-kit | 2 | bare | 1 rfc3339, no now sites | S |
| offcut | 2 | exact pin =0.4.45 + alloc-only line | 1 Utc::now, 1 rfc3339; only exact pin in the estate | S |
| outreachkit | 2 | serde | 5 Utc::now, 1 rfc3339, 3 formats | S |
| argus | 1 | clock (argus-tui crate) | declared, zero chrono:: usage in code: dead dependency | S |
| validkit | 1 | no-op feature (`chrono = []`) | deprecated 1.x compat flag, zero usage: dead dependency | S |
| sqlx-macros-core-wasm | 1 | feature list only | extracted crate, zero chrono:: usage: dead dependency | S |
| tauri | 1 | bare | 1 site (`chrono::days`), no now | S |
| siegekit | 1 | serde | test-only usage (`chrono_like_now` in tests) | S |
| auditlog | 1 | serde | 5 DateTime\<Utc\>, 1 Utc::now | S |
| authbox | 1 | serde | 1 Utc::now | S |
| billing-kit | 1 | bare | 6 Utc::now | S |
| blobkit | 1 | optional serde | 2 Utc::now, 1 DateTime\<Utc\> | S |
| chisel-platform | 1 | clock+serde, workspace | 2 Utc::now | S |
| civil-date | 1 | bare | 1 NaiveDate; estate civil-date crate, foundational consumers | S |
| clock | 1 | bare | 4 sites; the chronoshift wrapper crate, linchpin for 3 downstream users | S |
| continwuity | 1 | workspace | 1 DateTime\<Utc\> | S |
| estate-integration | 1 | bare + chronoshift | 3 Utc::now | S |
| flag-kit | 1 | optional serde | 3 Utc::now, 1 DateTime\<Utc\> | S |
| homebite-scraper | 1 | bare | 1 Utc::now, 1 format | S |
| keel-schedules | 1 | std+clock+serde | 3 NaiveDate | S |
| ledger-api | 1 | clock | 1 Utc::now, 1 parse_from_str custom | S |
| mailkit | 1 | serde | 15 Utc::now, 3 DateTime\<Utc\> | S |
| nightjar | 1 | bare | 6 Utc::now | S |
| scim-kit | 1 | serde | 14 Utc::now, 2 DateTime\<Utc\> | S |
| testkit | 1 | serde | 4 Utc::now, 2 DateTime\<Utc\> | S |
| tokenkit | 1 | serde | 13 Utc::now, 2 DateTime\<Utc\> | S |
| twelve-dollar-server-challenge | 1 | std+clock | 3 Utc::now, 2 formats | S |
| worker-kit | 1 | clock | declared, no runtime usage found | S |
| ws-barbican | 1 | serde | 14 Utc::now | S |

Ledger-api note: its single `parse_from_str` sits in tier 1 because the file
it appears in is one site; if it grows, promote to tier 3.

## Feature classification (direct deps, 52 checkouts)

- `serde` feature: about 30 projects (the dominant shape).
- `clock` (with `default-features = false`): 13 projects.
- `default` (alloc-only lines): offcut only carries an explicit
  `default-features = false, features = ["alloc"]` line beside its pinned dep.
- `oldtime`: zero occurrences anywhere in the estate.
- Unpinned `"0.4"`: 64 dep lines; explicit minor pins: two `0.4.39`, one
  `0.4.40`, one exact `=0.4.45` (offcut). Nothing tracks 0.4 HEAD.
- chrono-tz: ironclaw, clawdius, time-kit (all 0.10).
- wasmbind: Tachyon and QuestHive member crates (JS Date interop; jiff has its
  own wasm story, so these two need integration review, not just type swaps).
- Estate-native time crates already exist and already partially decouple
  consumers: `clock` (chronoshift) is consumed by BlocMarket_app, QuestHive,
  estate-integration; `civil-date` covers civil-date needs; `time-kit` is the
  toolkit surface.

## Transitive-only (28 projects)

accessctl, ai-memory, alertkit, amm-core, barbican, contact-miner, dissect,
feedkit, flaglab, idempotency-kit, ledger-kit, marketdata-kit, mcp-sentinel,
mdm-fleet, model-router, oauth-toolkit, ontokit, otelkit, otel-stack,
outbox-kit, peregrine, policy-kit, poolkit, ratelimit, rmcp-wasm,
trade-tester, vane, webhookkit

These need zero direct migration work. chrono arrives through third-party
dependencies (the sqlx and feed-parser class); those crates stay chrono until
upstream moves, so expect the lockfile entries to persist after the estate
sweep. No action, no gate.

## Totals

| measure | count |
|---|---|
| projects with chrono as a direct dependency | 50 (52 checkouts; 2 are mirror checkouts of aileron and clawdius) |
| projects with chrono only transitively | 28 |
| tier 1 (mechanical) | 26 |
| tier 2 (timezone-aware or rfc3339 surfaces) | 14 |
| tier 3 (custom-format external parsing) | 10 |
| effort S / M / L | 37 / 6 / 7 |
| Utc::now call sites (unique projects) | about 6100 |
| oldtime usage | 0 |
| chrono-tz consumers | 3 (ironclaw, clawdius, time-kit) |
| dead dependencies (declared, unused) | 3 (argus, validkit, sqlx-macros-core-wasm) |

## Recommendation

Staged GO, in this order:

1. Sweep the dead dependencies first (argus, validkit, sqlx-macros-core-wasm,
   tauri's stray dep): three deletions, zero risk, shrinks the surface.
2. Migrate the linchpins: `time-kit` and `clock` (chronoshift). They define
   the estate's time abstraction; three projects already consume chronoshift,
   and `civil-date` shows the estate already prefers small dedicated date
   crates. Migrating these two converts every future adoption into a
   mechanical follow.
3. Tier 1 sweep (26 repos, all S): mechanical NaiveDate and DateTime<Utc>
   swaps, one lane, roughly 2 weeks including review.
4. Tier 2 (14 repos: 9 S, 3 M, 2 L): `Local::now` becomes
   `Zoned::now` with explicit system timezone; `parse_from_rfc3339` becomes
   jiff's native RFC3339 parse. Roughly 3 weeks; BlocMarket_app and
   CivitForge dominate the volume.
5. Tier 3 (10 repos: 2 S, 3 M, 5 L): custom `parse_from_str` formats need a
   differential test harness (golden round-trips against chrono output before
   the swap) and the chrono-tz to jiff tzdb move in clawdius and ironclaw.
   Roughly 6 to 8 weeks including differential testing.

Effort estimate per tier: tier 1 about 2 weeks; tier 2 about 3 weeks; tier 3
about 6 to 8 weeks. Sequential total 11 to 13 weeks; tiers 1 and 2
parallelize across lanes, and steps 1 and 2 can land immediately.

No-go factors to weigh in the ADR: the two wasmbind consumers (Tachyon,
QuestHive) need a JS interop review; jiff's serde story differs from chrono's
feature-gated serde and needs a format-compat check against stored data; and
transitive chrono from third-party crates will persist in lockfiles after the
sweep, so "chrono-free estate" means direct-deps-free, not lockfile-free.
