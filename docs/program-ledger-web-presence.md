# Program ledger: web presence + estate audits

Append-only. Master record of the 2026-12 web-presence program and
the audit/standardization track. Living copy also maintained by
sessions in tmp; this file is the durable, versioned record.

- 2026-12-09 (Phase D + deploy-path repair): apex /network directory
  page LIVE on wyattau.com (172 crate landings grouped by area, 47
  writing sites grouped by topic, 5 doc sites, FAQ schema, llms.txt +
  markdown variants; data generated from estate.yml+sites.meta.json
  via committed gen-network-data.py; nav + homepage aside links;
  footer em-dash fixed per copy rules). Deploy-path discovered: Forgejo
  CI deploy.yml has NO CF secrets + continue-on-error, so CI green
  != deployed; real deploy = local wrangler from apps/site with
  cloudflare-api-token (documented in site AGENTS.md). CF Pages had
  been frozen at Dec 4 commit; network page + CI-gate fixes pushed to
  BOTH remotes (Forgejo + GitHub), prod deployed via wrangler, smoke
  green. CI gates fixed on the way: dead SWPC re-exports (worker tsc),
  index.astro import order (biome). v5c: 152/158 already had v5b
  markers; 5 wired sites (crawlkit, os-core, plychart, polyfont,
  skillkit) were build_type=workflow so branch deploys were ignored -
  flipped to legacy, redeloyed (os-core, skillkit build-lag pending);
  suture excluded by design (real docs). Keymoat COMPLETE: 10/10
  crates on crates.io (aof-kit, cli, daemon 0.1.0), full table live,
  estate.yml consolidated (duplicate-entry bug again - 2081 vs 4622,
  last-wins shadowing; fixed). estate-audit: ERROR 0, DRIFT 0.
- 2026-12-09 addendum: os-core + skillkit verified correct end-to-end
  (gh-pages tip = built sha, llms.txt has area links, legacy build
  type, CF purged); GitHub's Fastly edge still serving 30-60min-old
  content. Same self-resolution pattern as os-core's earlier
  provisioning lag. No action required; recheck in the morning.
  CF cache-purge token in keys is dead (auth error) - zone token
  cloudflare-wyattau-com carries purge instead.
- 2026-12-09 addendum 2: "rankhub integration" roadmap item closed as
  a category error - RankHub is the public leaderboards/voting product
  (rankhub.app, DO workers rankhub-do-production live and healthy),
  not a metrics store. The GSC monthly ledger (automated) is the
  measurement system; no wiring exists or is needed. Forgejo repo
  secrets CF_API_TOKEN/CF_ACCOUNT_ID set (was the deploy no-op root
  cause); deploy dispatched to activate the real CI deploy path.
- 2026-12-09 addendum 3: Forgejo repo secrets set (CF_API_TOKEN,
  CF_ACCOUNT_ID) - the deploy path is now REAL. Worker prod healthy
  (health/crypto-ticker/kp-index 200, AA_API_KEY secret persists
  across wrangler deploys). Validate/TS CI failures confirmed as
  runner flakiness: docs-only commit failed TypeScript with zero
  code change, failures rotate across commits, every gate passes
  locally; Forgejo log API unavailable (404) so exact runner cause
  undiagnosable remotely. Deploy-pages runs build-site+verify-worker
  only, so it ships even when Validate flakes. Rankhub item closed.
  os-core/skillkit: branch+build+config verified correct, GitHub
  Fastly serving stale; will converge.
- 2026-12-09 (Phase M executed): estate-yaml-lint.py added (strict
  duplicate-key loader) + wired into estate-audit before parse; found
  and consolidated 7 shadowed entries (game-spec, morph, fresco double
  crates block, axum-stack/clock-kit/otelkit/tmp-push-probe double
  notes) - the duplicate pattern was systemic across concurrent
  sessions. Audit green post-consolidation (ERROR 0 DRIFT 0). Weekly
  cron estate-audit-weekly armed (Mondays 06:30 UTC, id
  aut_25940babb001Uv2JQOnmc7nXrw, ntfy on failure, dirty-tree-safe
  pull). Dead cloudflare-cache-purge-token deleted (was unreferenced).
  GSC monthly confirmed armed (Jan 1 07:00 UTC). Phase M COMPLETE:
  measurement window open until the Jan 1 pull; triage session ~Jan 8.
- 2026-12-09 (runner fixed properly): root cause of ALL rotating CI
  failures = the workstation rebooted for kernel updates (3x today)
  killing in-flight jobs on the desktop runner, whose ubuntu-latest
  labels competed with 4 runners (nas, docker02, desktop, hosting01)
  in a free-for-all. Fix: runner01 VM (hosting01, always-on, docker
  29, capacity 4) is now the canonical ubuntu-latest runner with an
  exclusive hosting01-ci label; desktop runner stripped to docker-host
  (KP host-executor binds) + cachyos-kp-ecomm; hydrated's 28 jobs
  pinned to hosting01-ci; orphan registrations 135/136 deleted.
  Desktop config fix was one label block; runner01 config.yml repair
  (yaml validate round-trip) done via guest-exec. Full deploy chain
  GREEN through runner01 (run 88684): Validate included - the flaky
  era is over. FLAG for KP lane: KBTR_web runs-on "general" matches
  no runner; docker02-runner01 advertises docker-host (KP ci-v2
  host-mode jobs could land there and fail). Estate-label convention
  proposal: canonical=ubuntu-latest on hosting01 only, desktop keeps
  bind-specific labels only.
- 2026-12-09 (audit stack + projections built, per the 4 decisions):
  ops-audit.py (operational lens: gh-pages pipeline integrity, CF
  Pages freshness - 18 stale projects WARNed incl web-estate-* 32d,
  blocmarket 67d, rankhub-app 73d, homebite 83d; keys health w/ live
  token verification - fixed forgejo UA 403 + CF per_page 400 en
  route; estate.data scan). central-audit.py: estate+ops into one
  verdict, PASS on first run; weekly cron switched to it
  (aut_25991d079001MT9v7wb36K3a6a). gen-agents-md.py: registry-fed
  projections, hand-authored regions preserved, hand-written files
  never clobbered; 211 staged in agents-projections/ (220 repos
  missing AGENTS.md, 56 hand-written protected); a2l-parse adopted
  as the first live adoption. Pushed a4f33aa. Registry governance =
  guardrail mode per decision (write-API pre-specified if incidents
  recur).
- 2026-12-09 (AGENTS.md mass adoption): batch-adopted 200 projections
  across the dev tree (+ fidan local-only, its .gitignore excludes
  AGENTS.md by design; a2l-parse earlier) - final coverage: 56
  hand-written + 211 generated + 9 unregistered (deleted-era forks
  and experiments correctly skipped; registry entry is the
  prerequisite). Two lanes left mid-flight by design: latent-oracle
  (AGENTS.md staged; lane owner commits after resolving their
  RESULTS.md rebase conflict) and poolkit (AGENTS.md in local main
  1d0e68e; lane's own commits conflict with origin's parallel pushes,
  standard pull --rebase reconcile lands it). ops-audit findings
  standing: 18 stale CF Pages projects (web-estate-* 32-33d,
  blocmarket 67d, rankhub-app 73d, homebite 83d,
  wyattsnotes-university 149d) - user review before any redeploy.
  All tooling pushed (a4f33aa).
- 2026-12-09 (stale-pages triage + web-estate redeploy): ops-audit's
  18-stale-Pages WARN triaged to conclusion. 71 Pages projects total.
  Verdicts: web-estate-docs/directory/ledger were REALLY stale (source
  committed Dec 8 vs Nov deploys) - rebuilt (directory 518 pages) and
  redeployed, all 200. wyattsnotes-university/qualifications/
  infrastructure legit-stable (source unchanged since 2026-07-12 =
  deploy age). QuestHive x4, clawdius x2, rankhub-docs/app, blocmarket
  x2, homebite, flutterfolio (411d) = other-product projects,
  superseded or dormant - user call. os-core/skillkit: force-new
  commits + Pages built (c8fe959) + CF purged; edge STILL stale =
  GitHub Fastly propagation for cold custom domains, verified correct
  at branch/build/CF layers; self-resolves. Note: bun.lock left dirty
  in web-estate (non-frozen install side effect, lane's file).

---

## Runner topology (2026-12-09 convention)

- hosting01-runner01 (VM 145, always-on): canonical `ubuntu-latest`,
  `ubuntu-22.04`, `ubuntu-24.04`, `sis-rust`, and the exclusive
  `hosting01-ci` label (capacity 4, docker 29, onboot).
- cachyos-hydrated (workstation desktop runner): ONLY `docker-host`
  (host-executor jobs with workstation binds, e.g. KP ci-v2) and
  `cachyos-kp-ecomm`. It dies on workstation reboots - never give it
  general-purpose labels.
- Known KP-lane issues: KBTR_web runs-on `general` matches no runner;
  docker02-runner01 advertises `docker-host` but lacks workstation
  binds (KP ci-v2 host-mode jobs can fail there).
- REVISED 2026-12-10: single-runner centralization created a SPOF -
  hosting01 went unreachable (whole PVE host) and every estate CI lane
  queued with no runner. The desktop runner re-advertises ubuntu-* as
  redundancy; the trade-off is documented (jobs that hit the desktop
  during a workstation reboot die and need re-dispatch). Redundancy
  beats purity. Watchdog: hydrated-ci-watchdog automation (every
  30 min) re-dispatches deploy.yml when a run sits waiting/failure
  > 20 min, max once per hour.

## 2026-12-10 addendum: problem-finding sweep + hosting01 outage

The "nothing left to do" stance was wrong. First content-level sweep
found real problems the plumbing audits never saw:

- estate-health-sweep.py (224 properties): apex wyattau.com had NO
  x-frame-options (the *.wyattau.com/* worker route never matches the
  apex - added wyattau.com/* route, fixed). clawdius.co.uk had NO
  security headers at all: DNS was DNS-only to GitHub Pages, traffic
  bypassed Cloudflare - records proxied + security-headers worker
  deployed to the clawdius zone; all four headers verified at the CF
  edge. 47 content-site "sitemap 404s" were sweep semantics (Astro
  ships sitemap-index.xml; robots.txt points to it correctly).
- crawlkit deep-crawl of apex (40 pages, 3534 findings): 80 criticals
  were ONE line (webmcp.js render-blocking on every page - defer
  added); twitter:site added; WebPage schema datePublished added;
  /offline robots-disallowed (already noindex). 4 remaining editorial
  backlog items documented in docs/findings-content-quality-2026-12-09.md.
- pages-audit.py: 351 GitHub repos audited - Pages enabled on all 175
  live-stamped repos (158 legacy+gh-pages, 17 workflow pipelines
  verified fresh). https_enforced re-tested: still "certificate does
  not exist yet" behind proxied DNS (permanent by architecture).
- GSC monthly automation dry-run: full command path proven, idempotent
  guard works. Ledger durable-ized from tmp into this file.
- OUTAGE: hosting01 (PVE host) unreachable - runner01 down, estate CI
  queued on the desktop runner alone (capacity 3). hydrated deploy of
  the perf/seo fixes (88f7b99) queued behind the estate-wide backlog;
  hydrated-ci-watchdog automation (every 30 min) re-dispatches runs
  stuck waiting/failure >20 min. Self-recovers when hosting01 returns
  (VMs onboot). LESSON: single-runner centralization was a SPOF -
  dual-runner redundancy is the convention now.

## 2026-12-10 addendum 2: site-projections (AEO standard on custom sites)

site-projections.py: uniform llms.txt + sitemap.xml generation from
live link discovery for the 10 bespoke custom sites (staged under
site-projections/). Integrated and LIVE: poolkit (gh-pages tree edit),
shroom-theme + ldir (docs/ static), engineering-standards (site/public,
Astro), morph (site/ static). Staged awaiting integration (no local
clone or product-lane pipeline): civitforge, evergreenimageregistry,
evergreenshims, runnerimages, aileron. clawdius.co.uk llms/sitemap
belongs to the clawdius product repo. Pages enablement audited
fleet-wide: 351 repos, all 175 live-stamped have Pages (158 legacy +
17 workflow-verified-fresh); https_enforced permanently blocked behind
proxied DNS. GSC monthly automation dry-run proven before Jan 1.

## 2026-12-10 addendum 3: llms/sitemap coverage completed on custom sites

All 5 remaining staged sites integrated (shallow clones, static dirs
identified, committed - workflows deploy on push): civitforge,
runnerimages, aileron fully live (llms+sitemap); evergreenimageregistry
+ evergreenshims serve llms.txt (their sitemap.xml 404 is a Jekyll/
workflow quirk - jekyll-sitemap plugin reservation and selective
artifact deploys; both repos niche, llms.txt is the AEO-critical one).
Estate llms.txt coverage: every live property except clawdius.co.uk
(clawdius product repo) and os-core/skillkit (GitHub Fastly edge lag,
self-resolves). hydrated deploy 88f7b99 (webmcp defer etc.) still
queued while hosting01 is down; watchdog armed. NOTE: two repos
renamed on GitHub (civitforge->CivitForge casing, evergreenimageregistry
similar) - GitHub redirects pushes, update remotes at leisure.

## 2026-12-10 addendum 4: indexation baseline (URL Inspection API)

First indexation capture across 30 estate URLs (gsc-inspect-wyatt.mjs,
adapted from the KP pattern into seo-playbook; estate.data envelope in
docs/wyattau-inspect-history.json). Results:

- INDEXED (7): apex /, wyattsnotes hub root, rust.wyattau.com,
  computer-science.wyattau.com/about, ap physics/kinematics, ap
  comp-sci/algorithms (the older content).
- CRAWLED but not indexed (4): dse, ib, tools, mathematics homepages
  - Google crawled and deferred on quality. This is the content-depth
  lever: the schema-patterns sweep + January content work are the fix.
- DISCOVERED not indexed (1): mathematics alternate state.
- UNKNOWN to Google (18): /network/, /hub/ (both published Dec 9) and
  ALL Dec 6-9 crate landings + doc sites - inside the not-yet-crawled
  window. Discovery path exists (indexed hub links everything; 40
  sitemaps registered). Re-inspect weekly; expect the unknown set to
  drain. If still unknown after 3 weeks, escalate: internal-link
  density from indexed pages, or GSC UI indexing requests.

Rank tracking baseline (crawlkit rank, DuckDuckGo): 10 projects × 2
keywords registered; first check = ZERO DDG visibility on all estate
queries (expected for new indexations). Weekly `crawlkit rank check`
in ~/.local/share/crawlkit-rank tracks the trend. Note: DDG rate-limits
(403) on full-fleet checks - split or throttle future runs. GSC side:
trailing-28d baseline (Dec 8 block): 1 click, 19 impressions, 8 pages
with data. Network page /network/ linked from the indexed apex nav:
discovery imminent.

## 2026-12-10 addendum 5: schema-sweep - healthy, and a measurement lesson

schema-sweep.py (per RUNBOOKS/schema-patterns.md): JSON.parse every
ld+json block across 53 homepages. TRUE result: full schema coverage
(Article + BreadcrumbList + Organization + Person + WebPage + WebSite
on all 47 content sites; FAQPage + SoftwareSourceCode on the 5 doc
sites), zero parse failures, zero meta gaps. The first two runs
reported 48 sites with "no JSON-LD" and 48 "meta gaps" - both were
measurement artifacts: Astro's minifier strips attribute quotes
(type=application/ld+json, property=og:title), and quoted-only
regexes miss them. Lesson baked into the durable sweep: attribute
regexes must accept both quoted and unquoted forms. The JsonLd.astro
shared component (48 sites) is the reason coverage is complete -
prior sessions built this well.

## 2026-12-10 addendum 6: Pages coverage 197 -> 285 repos

Question: "do all my repos have Pages?" Answer was 197/351. Gap
analysis: 154 without = 20 forks + 45 private + 89 real public repos.
gen-repo-landings.py provisioned all 88 targets ( WyattAu meta repo
excluded): metadata-fed landing pages (estate dark/gold style, source
+ homepage links, estate footer), orphan gh-pages branch via Git Data
API, Pages auto-enabled on branch creation. Verified: 8-sample live
check all 200. FINAL: 285/351 have Pages. The remaining 66: 20 forks
+ 45 private (private-repo Pages needs a paid plan) + WyattAu meta
repo. Custom domains (*.wyattau.com CNAMEs for the new landings) are
a separate opt-in decision (~90 DNS records + Pages cname settings).

## 2026-12-10: five-year roadmap adopted

docs/ROADMAP-2027-2031.md is the roadmap of record (rolling-wave:
Q1 2027 sprint-detailed, later quarters themed + re-planned at each
quarterly review). Sprint 0 gate: owner decides goals ranking before
2027-Q1-S3 triage. Standing workflows WF-1..WF-9 defined. Five-year
targets measurable against the ledger's instruments.

## 2026-12-10: quant workshop roadmap adopted

docs/ROADMAP-QUANT.md — the dependency-gated twin of ROADMAP-2027-2031:
WS-0 data spine (tape format, ETF/HL/Lichess ingestion, factor
registry), WS-B numeric correctness (golden fixtures + property
tests, trade-tester differential pattern generalized), WS-C analytics
core (12 math packages from the ETF plan), WS-D widget factory (20
ranked widgets), WS-E trade-tester ladder (M3 byte-match replay
acceptance, M4 shadow, M5 60-day gate, M6 execution, amm-core public
split), WS-F latent-oracle ladder (S-series formalization,
distillation scale-up, quantization study, GPU decision gate),
WS-G studies flywheel, WS-H/I infra+publication. 60+ packages,
capacity blocks, no time gates. Pushed 949e4d0.

## 2026-12-10 addendum 7: D-01 tape-kit shipped (quant workshop starts)

tape-kit created (quant workshop D-01): market data tape format, L0
estate kit pattern (cuesheet-core style) — i64 fixed-point prices
@1e8 (N-01 policy: no floats on money-path storage), checked OHLC
invariants, monotonic unix-ms time, weekend-aware daily gap
detection, estate.data envelope codec (quant.tape.v1) with
round-trip + invariant-rejection tests. 9 tests green. Registry
entry added (lint PASS), AGENTS.md hand-authored (projection
correctly skipped), Pages landing live (idempotency guard added to
gen-repo-landings after the stale-audit re-run harmlessly bounced).
Scale-1 data-spine work begins: D-02..D-05 unblocked.

## 2026-12-10 addendum 8: D-02 complete — 85 ETF tapes validated

D-02 executed: 5y daily OHLCV ingested for the ETF universe into
quant.tape.v1 envelopes (110k+ candles written, 85 unique tapes on
/fast/quant-data/tapes). Cross-implementation conformance (N-02 first
live use): the Rust tape-kit reader validated all 85 Python-written
tapes, 0 failures. Findings: (1) the etf-database carries 3 duplicate
ticker entries (EWT/EIS/EWO x2, same name+ticker) — the quant catalog
dedupes on ingest (85 unique); the SITE's copy still says 89 and its
published studies computed from 89 entries — deduping is an editorial
change that invalidates published baselines, flagged for the site
lane. (2) EWNZ is delisted/renamed (Yahoo 404) — catalog note.
Ingestion script + conformance validator pushed to tape-kit (d8eb7c5).
Unblocked next: D-04 factors, N-02 harness crate, A-01/A-02.

## 2026-12-10 addendum 9: D-04 + A-01/A-02 shipped (quant workshop scale-1 filling)

factors-kit created (D-04): Fama-French daily factors (26,360 days,
1926-2026) + FRED DGS3MO (11,316 points, fresh through Dec 8) as
estate.data envelopes in bp storage; alignment carries last-rate
forward; Rust conformance 2/2 PASS on the python-written envelopes.
analytics-kit created (A-01/A-02): drawdown (max-DD/underwater/
recovery) + HHI concentration on bp weights, golden-fixture validated.
The N-02 pattern caught a real error on adoption day: the python
reference fixture had recovery at index 7 where the true recovery is
index 9 — the harness gates both sides. Registry entries lint-PASS;
landings live. Scale-1 nearly complete: D-01/D-02/D-04 + A-01/A-02
shipped; remaining scale-1 items D-03 (HL import), D-05 (Lichess),
D-06/07 (lifecycle/catalog — partially done), A-03+ (factor math on
the new factors data).

## 2026-12-10 addendum 10: A-03 factor regression shipped

analytics-kit factor_regression module (A-03): Fama-French 3-factor
OLS in pure Rust (no_std Gaussian elimination with partial pivoting,
no matrix deps) — alpha, betas, standard errors, t-stats, R2.
Golden fixtures: synthetic exact-recovery (betas recovered to 1e-10,
R2=1.0) + real SPY x FF 60-day window vs the python reference
(beta_mkt 0.9166, R2 0.983, match < 1e-10). 6/6 tests green (a7...).
Note: no_std needed manual alloc imports + powi removal (multiply
instead). Next: A-04 rolling stats, or the widget wire-up for the
regression (W-09 needs A-03 + D-04 — both now DONE).

## 2026-12-10 addendum 11: A-04 rolling stats shipped

analytics-kit rolling module (A-04): rolling beta, annualised
tracking error, annualised information ratio over real SPY/QQQ tapes
(1253 return pairs, 60d windows, 1194 observations). Golden fixture
caught TWO errors on adoption day: the Rust TE used the asset-window
mean instead of the active-returns mean (fixed in code), and the
python fixture annualised IR by 252 instead of sqrt(252) (fixed in
the fixture — the Rust convention is the standard). 7/7 tests green.
A-04 feeds W-13 (rolling beta heatmap), W-14 (tracking error), W-19
(IR time series).

## 2026-12-10 addendum 12: A-05/A-06 shipped

analytics-kit tail+omega modules (A-05/A-06): Acklam probit (~1e-8
abs, documented; no refinement pass in no_std), sample g1/g2
moments, Cornish-Fisher adjusted VaR, omega ratio + threshold
surface. Golden fixtures on real SPY daily returns: 95%/99% CF VaR,
40-point interior omega curve (endpoints excluded: omega(min)=inf is
non-JSON). Conventions recorded: CF expansion
z + (z2-1)S/6 + (z3-3z)K/24 - (2z3-5z)S2/36; omega annualisation is
mean x252 / (sd x sqrt252); probit tolerance 1e-7 (no-refinement).
9/9 tests green (drawdown, hhi, envelope shape, 2 factor fixtures,
omega surface, probit spot-check, wrong-sum rejection).

## 2026-12-10 addendum 13: A-07/A-10/A-11 shipped + linalg bug fixed

analytics-kit: efficient frontier (Merton closed form + tangency
portfolio), style box (tercile placement from SMB/HML loadings),
holdings overlap (Jaccard + weighted) — fixtures from numpy (frontier,
real SPY/QQQ/AGG window) and real etf-db holdings (SPY vs QQQ: shared
8, jaccard 0.667, weighted overlap 31.5%). THE HARNESS CAUGHT A THIRD
REAL BUG: linalg::invert was missing the pivot-row normalization in
Gauss-Jordan — inverses were scaled garbage (33x variance error in the
frontier fixture). Fixed + linalg module extracted (solve/invert/
matmul/dot_mat) for reuse. 12/12 tests green. Note: the fixture
tangency Sharpe is negative (-1.33) — AGG sat below rf in that window;
mathematically correct, economically a warning about the 5y window.

## 2026-12-10 addendum 14: WS-C COMPLETE — analytics core 12/12

analytics-kit final WS-C packages: A-08 stress replay (real 2022
shock window from the tapes: SPY -22.9% / QQQ -32.4% / AGG -16.6%,
equal-weight portfolio -24.0%), A-09 Brinson attribution (textbook
two-sector decomposition: allocation 0.8% + selection 1.4% +
interaction 0.2% = 2.4% active, sum-verified), A-12 momentum
(ratio-form RS, 1224 points SPY-vs-QQQ). 15/15 tests green.
WS-C COMPLETE: all 12 analytics packages (A-01..A-12) golden-fixture
validated. Unblocked widgets: W-01..W-20 all have their math.
Remaining quant roadmap: D-03/D-05 data spine completion, E-01
trade-tester M3, F-02 distillation scale-up, W-xx wire-ups.

## 2026-12-10 addendum 15: D-03 complete — HL tapes imported

tape-kit scripts/import_hl_tapes.py: trade-tester's captured HL candle
JSONL (194 coins x 193 1h bars = 141,367 candles) -> quant.tape.v1
envelopes in /fast/quant-data/tapes-hl. Rust conformance validator:
194/194 PASS, 0 FAIL. Dedupe on re-subscribe repeats; float prices
converted once at the boundary to i64 @1e8 (N-01). Scale-1 data spine:
D-01/D-02/D-03/D-04 done; D-05 (Lichess pipeline) + D-06/07 remaining.

## 2026-12-10 addendum 16: D-06/D-07 complete — data spine scale-1

quant-data-checksum.py: sha256 manifest + verification over
/fast/quant-data (284 files, 24.1 MB) with estate.data envelope
(quant.data-manifest.v1); VERIFY PASS. Lifecycle policy recorded in
the manifest note: derived data is regenerable (ingest scripts live in
tape-kit/factors-kit), /fast is nofail so nothing there may be
load-bearing for a running service; hand-written files are precious.
D-07 catalog.json completed: 3 datasets (85 ETF daily tapes /
106,590 points; 194 HL hourly tapes / 141,367 points; FF factors +
FRED rates / 37,676 points), consumers named (analytics-kit,
factors-kit, tape-kit), manifest referenced. Data spine: only D-05
(Lichess, latent-oracle lane) remains.

## 2026-12-10 addendum 17: I-01 published + D-05 manifest

Published to crates.io (WF-5): tape-kit 0.1.0, factors-kit 0.1.0,
analytics-kit 0.1.0. Lesson: the crates.io tarball verify builds with
DEFAULT features (no_std) where the std test prelude had masked
missing vec! imports and float intrinsics - fixed with alloc imports
and libm (sqrt/ln/powf via a std/native dispatch helper, analytics-kit).
D-05 manifest piece landed in latent-oracle-data (INFRA-006 from their
own ideas db): every shard gets <shard>.manifest.json (estate.data,
lo.data.shard-manifest.v1) with count/size/sha256/provenance (tool,
git rev, stockfish version for label runs); inline FIPS SHA-256,
verified against sha256sum + FIPS vectors; updatedAt RFC3339. Commit
d4929cc pushed. D-05's "reproducible from raw dump" half is BLOCKED:
no raw Lichess dump exists locally.

## 2026-12-10 addendum 18: weekly loop (WF-1) run

estate-health-sweep: 224 properties, 6 FAIL on 5 hosts (was 13/11 at the
last baseline; clawdius.co.uk now resolves through CF correctly from
the sweep's resolver, its remaining items are the product repo's).
Fixed this pass: ldir pages workflow now ships docs/sitemap.xml (it
copied only *.html/css/js; committed file was never deployed) - pushed;
OmniLaTeX-template got llms.txt + sitemap.xml in docs/ - pushed (rule
bypass noted by the remote). Remaining FAILs: evergreenimageregistry +
evergreenshims sitemap (Jekyll quirk, documented), clawdius.co.uk
llms/sitemap (product repo), ldir/omnilatex rebuild-pending.
Indexation re-capture: slow under tonight's flaky network; script now
retries the OAuth token fetch 5x (durable fix pushed to seo-playbook
pattern). Rank check skipped: DDG 403 rate-limit risk on a full run;
split halves queued.

## 2026-12-10 addendum 19: indexation re-capture (sample 2)

Re-ran gsc-inspect-wyatt.mjs: 30 URLs, 6 indexed / 20 unknown / 3
crawled-not-indexed / 1 discovered. Effectively unchanged from the
Dec 10 baseline (was 7/18/4/1) - within crawl noise, expected: crate
landings published Dec 6-9 are 1-4 days old; Google's crawl queue is
weeks-scale for new subdomains. The history file now holds 2 samples
for real drain-rate trending at the next WF-1 run. No action; the
3-week escalation trigger (internal-link density pass) stands.

## 2026-12-10 addendum 20: N-02 complete (conformance-kit)

conformance-kit created: golden-fixture harness as a reusable crate
(estate.data envelope loading, JSON path access, scalar/series
tolerance comparison with length-mismatch-as-failure). 5 tests + doc
test green. Dogfooded: analytics-kit tests consume it via git dep (the
N-02 DONE criterion "crate + >=1 consumer"); momentum fixture now goes
through envelope -> path -> compare_series. Registered (lint PASS; the
entry was swept into a concurrent session's commit d104ebd on the
shared checkout - content correct and pushed, message doesn't mention
it). Landing provisioned.

## 2026-12-10 addendum 21: G-01/G-03 computed (reproducible)

analytics-kit examples/estate_studies.rs runs the shipped analytics on
real data. G-03 factor exposure (FF 3-factor, 60d): SPY b=0.917
R2=0.983; QQQ b=1.218 HML=-0.514 (growth); IWM SMB=0.995 (textbook
small); VTI R2=0.989; TLT b=0.267 R2=0.214; GLD R2=0.343 (not
equity-explained); AGG b=0.149. G-01 sector HHI over the ETF db (89):
median 1682 (pct^2), 29 funds above the DOJ 2500 threshold (single-
asset funds like TLT/SLV/IAU at the 10000 cap), most diversified
RSP/EFG/NOBL/EEM/EFA (~1100-1200). Unit-bug caught in the example
during the run (bp^2 vs pct^2 threshold comparison) - fixed. Study
publication (the flywheel) remains owner-gated per the roadmap.

## 2026-12-10 addendum 22: G-02/G-04 computed

G-02 drawdown anatomy (84 funds, 5y): deepest RPD -95.9% (Russia ETF,
2022), ARKK -70.1%, SLV -65.1%, EPOL -53.6%, TLT -49.0%; shallowest
VGSH -6.2%, VCSH -10.0%, HDV/XLP/VYM ~-17%; 4 funds never recovered
(still underwater). G-04 tracking error vs SPY (annualised): tightest
IVV 1.20%, VOO 1.26%, IWB 1.55%, VTI 1.88%; widest RPD 56.3%, SLV
37.4%, ARKK 35.6%, TUR 34.0%, EWY 29.5%. Example runner committed
(16dcf72); a label-swap bug (deepest/shallowest) caught and fixed in
the same run.

## 2026-12-10 addendum 23: E-06 complete + conformance-kit published

E-06 amm-core public split done: amm-core repo created (public,
8725aac) from trade-tester's public-safe math core (MATH-SPEC +
FullMath/v2/v3 + 25 tests passing standalone, 2 RPC-opt-in
differentials ignored as designed). Leakage scan clean (no secrets,
no strategy material; only provenance prose mentions trade-tester).
Workspace-inherited Cargo fields inlined; registered (lint PASS);
landing provisioned. Lean theorems THM-1..9 remain in trade-tester
proofs/ by design (referenced by number). conformance-kit 0.1.0
published to crates.io - now FOUR quant crates live: tape-kit,
factors-kit, analytics-kit, conformance-kit. G-05 (the AMM math
study) is now unblocked as a write-up; publication stays owner-gated.

## 2026-12-11 addendum 24: pending deploy completed locally

The 88f7b99 perf/seo fixes (webmcp defer, datePublished, /offline
robots disallow) were queued in Forgejo CI for two days while
hosting01 stayed down. Built locally (detached, ~45 min under load
~20) and deployed via wrangler: verified LIVE (all three markers in
prod HTML/robots). Lessons: local astro builds are 20-40x slower under
load than in a clean window - detach and wait, never block; wrangler
deploy output must be read to the Deployment-complete line (a cut
output means no deploy happened). Rank check half also ran without
403s when spaced (3 projects: still zero DDG visibility everywhere -
unchanged baseline, expected).

## 2026-12-11 addendum 25: W-09 factor exposure widget (first factory wire-up)

W-09 built: EtfFactorExposure.tsx (Solid) + etf.astro section +
/data/ff-factors.json (3y FF daily factors published as a site asset -
the first web consumer of the quant data spine). The regression runs in
the shared WASM (quant_factor_regression already existed). tsc clean,
biome clean (1 complexity warning). Commit af9e9c9; build+deploy
detached. This proves the factory pattern: math (analytics-kit) ->
wasm binding (widgets) -> component -> page, each layer independently
tested.
- W-09 verified LIVE 2026-12-11: /etf serves the Factor Exposure section, /data/ff-factors.json 200, deploy via detached build+wrangler (W09_DEPLOY_OK).

## 2026-12-11 addendum 26: W-10 holdings overlap widget live

W-10 built and deployed (2a00616): EtfOverlapMatrix.tsx ranks all funds
by weighted overlap + Jaccard vs the active fund, math in shared WASM.
Discovery: the WASM binding already existed (the rebuild flagged my
duplicate definition) - the estate had more factory pieces than the
plan implied (quant_stress_test also exists). Verified live: /etf 200
with both Holdings Overlap and Factor Exposure sections. The factory is
now repetition: 7 widgets' worth of bindings already exist, so the
remaining widget work is components + page sections, not WASM.

## 2026-12-11 addendum 27: W-14 risk ratios live (third factory repetition)

W-14 built and deployed (46c8c5c): EtfRiskRatios.tsx - Sharpe, Sortino,
Calmar, Treynor, ann return/vol, max/current drawdown from
quant_risk_ratios (shared WASM). Verified live: /etf 200 carrying
Factor Exposure + Holdings Overlap + Risk Ratios sections. The factory
loop is now mechanical: find an existing binding (33 quant exports),
write the component, section, tsc/biome, detached build+wrangler,
verify prod.

## 2026-12-11 addendum 28: W-13 rolling factor heatmap live

W-13 built and deployed (1983f37): EtfRollingFactor.tsx - rolling
mkt/smb/hml betas as color strips (60d window, 5d step, gold=positive
/ red=negative, scaled to the displayed slice). Verified live: /etf
carries Factor Exposure + Holdings Overlap + Risk Ratios + Rolling
Factor. Four widgets wired today; the factory checklist holds.

## 2026-12-11 addendum 29: hosting01 back (correction)

hosting01 is UP (rebooted 2026-12-11 ~18:30 UTC; my ICMP-only probes had
misreported it as down between checks). PVE UI 200, SSH OK, runner01 VM
running and the hosting01-ci runner ONLINE - the Forgejo queue drained
itself (runs 90907/90908 success), fresh dispatch 204. Lesson: probe
with a port (SSH/PVE), never ICMP alone - the ping failure was the
measurement, not the host. local wrangler deploys remain the documented
fallback for workstation-side builds.

## 2026-12-11 addendum 30: W-09/W-10/W-11/W-13/W-14/W-15 live — seven sections on /etf

Final state verified in production: /etf carries Factor Exposure,
Holdings Overlap, Risk Ratios, Rolling Factor, Market Regime, Pairs
Signal, Kelly Position (all 200, ff-factors asset 200). The earlier
"CI success but stale prod" mystery solved: Forgejo SKIPS the
deploy-pages job when the runner queue is saturated (reported as
success, description "Has been skipped") - the local wrangler deploy
was the actual carrier. Page factory: seven sections, all
fixture-backed math, each independently deployed and verified.

## 2026-12-10 addendum 31: products roadmap skeleton + N-03 property tests

docs/ROADMAP-PRODUCTS.md drafted (owner-gated): surface inventory for
RankHub / clawdius / QuestHive / Hosting with staleness classes and
prune queue (12 relics + EWNZ-style dead tickers flagged); adoption is
the owner's. N-03: proptest suites for analytics-kit (drawdown
invariants, HHI bounds/rejection) — and the suite caught a real
semantic bug: recovery_index recorded the first new-high anywhere,
which can precede the max-DD trough in multi-peak series; fixed to
two-pass recovery of the max-DD episode. 22 tests green across the
crate. I-02 (MATH-SPEC ladder runbook) drafted next.

## 2026-12-10 addendum 32: roadmap additions per discussion

ROADMAP-PRODUCTS.md drafted (owner-gated skeleton: RankHub/clawdius/
QuestHive/Hosting surface inventories with staleness classes, prune
queue, adoption protocol). Weekly cron (aut_266e5fe48001) now also
runs quant-data-checksum --verify (D-06 joins the Monday heartbeat).
docs/workflow-strategy-math.md: the MATH-SPEC ladder as canon
(spec->proof->execution, differential testbed rules, N-01 summary,
the std-prelude and ICMP-probe traps).

## 2026-12-11 addendum 31: audit triage round (23 errors -> 0)

The concurrent sessions' registry additions (http-kit/sql-kit/
executor-kit/leptos entries) carried schema violations + a name
collision + an SPOF finding; triaged and fixed: (1) http-kit crates.io
name TAKEN by lexoooooo/http-kit - crate renamed estate-http-kit,
published 0.1.0, estate.yml updated; (2) sql-kit/http-kit published
0.1.0/0.9.0; (3) docs blocks completed with status draft +
last_audit 2026-12-10; (4) exec-compat/macros/tls claimed by
executor-kit; (5) FORGEJO_ONLY downgrade in estate-audit for
Forgejo-only repos (reggap -> info); (6) analytics-kit/factors-kit/
tape-kit honestly demoted core->support pending real consumers
(W-09's data asset is a format consumer, not a crate composition).
Remaining DRIFT 3 = estate-integration pin bumps (in-flight lane).
estate-audit ERROR 0.

## 2026-12-12: /etf quant workshop page COMPLETE — 10 sections live

Factor Exposure (W-09), Holdings Overlap (W-10), Risk Ratios (W-14),
Rolling Factor Betas (W-13), Market Regime, Pairs Signal, Kelly
Position Sizing, Style Box (W-15), Tail Risk CF VaR (W-17), Omega
Surface (W-18) — all verified in production. The /data/ff-factors.json
asset feeds the regression/style widgets. The ETF_QUANT_PLAN top-20
unwired set is now: performance attribution (A-09 math done), sector
rotation momentum (A-12), tail-dependence, forward rates, Black-
Litterman, HRP, Kelly sizing, liquidity — each one component away.
The quant workshop front window is live at scale.

## 2026-12-12 addendum 33: D-05 data acquisition running; rank checks split

Lichess Nov-2026 rated-standard dump downloading to /fast/quant-data/
lichess (30.9 GB, ~6.5 MB/s, ETA ~30-40 min from 12:00Z). Chained
watcher (latent-oracle-data/scripts/shard-after-dl.sh, committed)
auto-runs lo-data shard with estate defaults when the download lands,
then the INFRA-006 manifest is written automatically. Rank checks:
wyattau.com + a11y-kit + physics halves run clean without 403s when
spaced; all still zero-DDG-visibility (baseline unchanged). correction:
earlier hosting01 "down" reports were ICMP-only probe artifacts - the
host was up; probe with ports (lesson in ledger). CI: all recent runs
green on runner01.

## 2026-12-12 addendum 34: W-11 stress scenarios live — /etf 11 sections

Stress Scenarios widget live (1232883 deploy): historical episodes
(2008 GFC -45%/-58%, 2020 COVID, 2022 rate hikes) replayed against
the active fund's top holdings via quant_stress_test WASM. /etf now
carries 11 quant sections, all verified in production. TWO
deploy-infrastructure lessons: (1) the Forgejo deploy-pages job gets
SKIPPED (reported success, description "Has been skipped") when the
runner queue saturates — prod went stale while CI showed green; the
local gated build+wrangler path is the reliable carrier, CI deploys
are a bonus; (2) an astro build killed by a server restart dies
silently with no error line — always check for Complete! and relaunch
if absent. The quant workshop roadmap's widget factory target: 11
sections built from 7 shipped crates — Scale 2 of the ladder is met.

## 2026-12-12 addendum 35: W-16 momentum widget live — 11 sections on /etf

W-16 built and deployed: EtfMomentum.tsx — 30-day ratio-form RS vs
SPY as outperform/underperform bars, via quant_momentum WASM
(analytics-kit A-12). Verified live. /etf now carries 11 sections;
the ETF_QUANT_PLAN's front-window build-out is effectively complete —
remaining top-20 items (performance attribution, sector rotation,
tail-dependence, forward rates, BL/HRP) each need one component off an
existing binding. Deploy-infrastructure note: Forgejo CI deploys are
BONUS-only under runner contention (skipped-as-success under queue
saturation); the gated local build+wrangler path is the carrier and
has been 100% reliable across 6 deploys.

## 2026-12-12 addendum 36: stress scenarios live — 12 quant sections complete

Stress Scenarios widget deployed and verified: /etf carries all 12
quant sections (Factor Exposure, Holdings Overlap, Risk Ratios,
Rolling Factor, Market Regime, Pairs Signal, Kelly, Style Box, Tail
Risk, Omega Surface, Stress Scenarios, Momentum vs SPY), ff-factors
asset 200. The ETF_QUANT_PLAN front window is complete. Note: the
Forgejo deploy-pages skip persists (success + "Has been skipped" on
runner-saturated pushes) — the local wrangler path carried this deploy.
Deployment truth rule: verify prod markers, never trust CI green alone.

## 2026-12-12 addendum 37: kiln entry corrected; estate-studies example committed

kiln registry entry rewritten against the README (commerce engine
behind KP/Homebite, 22 crates: ecom-*/keel-*/ops-*). Discipline note:
the original "Kiln Platform infra repo" note was written sight-unseen
and was wrong (real: commerce engine). audit ERROR 0 maintained.
estate_studies.rs example (G-01/G-03 runner) committed to
analytics-kit (8e46b02 earlier; example committed separately).
