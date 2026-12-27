# Estate measurement sweep (2026-12-27)

> Informative MEASURE report: items 151-154, 159, 170, 191, 198 of the
> third expansion batch, measured rather than discussed. Commands are
> recorded so the numbers move next sweep. All numbers are workstation
> tree snapshots taken 2026-12-27.

## Lean proofs (151-154)

| Repo | `sorry` occurrences (tracked .lean) | .lean files |
|---|---|---|
| accounting-spec | 1 | 1 tracked at repo root (lake sources excluded) |
| clawdius-spec | 4 | 23 |
| clawdius, clawdius-driver, clawdius-maint | 0 | 3/3/6 |

Drift flag: accounting-spec AGENTS.md claims "4 of 15 theorems sorried"
(dated 2026-10-29); today's grep finds 1 `sorry` occurrence. The claim and
the tree disagree: either the sorries were resolved and the doc is stale,
or the count is theorem-level vs occurrence-level. LP follow-up: the sorry
budget (item 154) should count theorems, not occurrences, and AGENTS
claims must carry a date + command.

## Crates.io consumption telemetry (159)

First 100 estate crates by downloads (of ~175 published): sum 117,050.
Top 10: tokenkit 17,879; cryptkit 15,454; breaker 11,003 (2.0.2);
loop-retry 10,883; validkit 9,832 (1.4.0); healthkit 9,671; throttle-kit
8,987 (3.1.1); ws-kit 7,580; envstack 7,577; metrics-kit 7,546.

```sh
curl -s -A 'wyattau-estate-audit (wyatt@wyattau.com)' \
  'https://crates.io/api/v1/crates?user_id=404181&per_page=100&sort=downloads'
```

Reading: the consumed surface is the middleware ring (breaker, throttle,
retry, health, validkit, metrics). Decomposition decisions (ADR-0046)
should weigh this: high-download crates are load-bearing contracts; a
zero-download crate is a decomposition candidate.

## Lockfile staleness (170)

286 checkouts carry Cargo.lock; 13 exceed 90 days untouched:
amm-core, blobkit, estate-data-kit, group-kit, report-kit (all with
1970-dated import commits, i.e. never refreshed since import), tao,
tauri, wry (vendored forks: expected staleness, out of scope), axum-server,
crdt-demo, cryptkit, latent-oracle-data, pid-manager (91-218d).
The five estate crates with 1970 imports are the actionable set; vendored
forks are declared-stale by nature.

## Forgejo migration completeness (198)

Checkout remotes: forgejo-primary 19, github-primary 398 (4.6% migrated).
The canonical-forge decision (ADR-0051) makes this the migration backlog;
the audit command:

```sh
for d in */; do git -C "${d%/}" remote get-url origin 2>/dev/null; done \
  | grep -c forgejo
```

## estate.data kinds registry (191)

Seeded from `estate-registries/tools/validate.py` KINDS:
estate.registries.{incidents,ontology,meta-graph,lint-candidates,...}.
Full harvest attempt was memory-killed (rg over the whole dev tree); a
bounded harvest (per-repo, `*.json` only, `--max-filesize`) is the
follow-up, landing as `tools/mk_kinds.py` in estate-registries when the
first consumer needs it (EP-3). Filed to the SM-12 queue.

## Second pass: deprecations, strategies, panics, owners (166, 175, 177, 163)

| Sweep | Finding |
|---|---|
| `#[deprecated]` (166) | estate-authored kits: 0 uses (hits are vendored forks: cargo-semver-checks 46, tauri/wry/tokio-wasm/rmcp-wasm/sqlx-core-wasm; projects: tachyon, pdfcraft, chisel-doc). The AP-5 deprecation feed has no producers: deferred until the first estate kit deprecates an item (EP-3) |
| proptest strategies (175) | 10+ repos carry their own: QuestHive 35 files, suture 29, tachyon-head-wt 22, obs-kit 18, os-core 14, rt-kit 10, ferro 9. EP-3 fires: the shared strategies crate is justified; scaffold pass owed |
| Panic inventory, L0 leaves (177) | src-only `unwrap/expect/panic!` counts: dsp-core 126, salting 79, geo-kit 53, simd-tokenizer 19, color-kit 1, json-envelope 1. dsp-core/salting/geo-kit are the certification targets; the L0-leaf panic-free audit (item 177) starts there |
| Crates.io owners (163) | tokenkit, breaker, validkit: single owner WyattAu each; no hygiene issue |

First pass included test code in the panic counts; the src-only pass above
is the honest number. book-kit and janus_docs checkouts exist (160 sweep
queued); the sorry budget (154) is queued behind the theorem-count
decision flagged in §Lean proofs.

## Third pass (execution of the deferrals)

| Sweep | Finding |
|---|---|
| REQ orphans estate-wide (152) | zero: all 7 REQ-WIRE ids have code references in wire-kit (8/3/11/9/7/5/3 files). The spec-to-code anchor discipline holds; the detector is this loop, run per sweep |
| Dead-law baseline (157) | id citations across the tree: IR 223, DL 171, DB 139, AB 127, TR 74, FM 41, PK 39, AP 37, CN 33, SV 29, EN 24, FZ 22, OP 19, UO 15. Caveat: prefix collisions inflate short prefixes (DB/AB/AP match foreign text); zero-citation detection needs exact-id matching per standard. Baseline recorded; the new standards already earn citations |
| THREAT-MODEL freshness (174) | 10 THREAT-MODEL.md files sampled, ages 57-106d: no rot today. A 180d freshness gate is justified when any crosses it |
| deny.toml adoption (165) | 187/417 checkouts (45%): license propagation has its substrate; the gap is the unconverted half |
| L0 example coverage (161) | 7 of 8 sampled L0 kits carry zero `# Examples` sections (salting: 5). The rollout baseline: every kit below 1 example is a work item |
| Scan boilerplate (193) | measurement inconclusive (the scripts' exclusion mechanisms differ in shape); EP-3 not yet satisfied either way. Stays declined-by-canon until duplication is measured |
| Strategies crate reservation (175) | `proptest-strategies`, `estate-strategies`, `wyattau-strategies` are all free on crates.io. Decision: `estate-strategies` (naming-convention Rule 2, {domain}-{concern}); scaffold under OmniRust is a DONE-criteria task: `cargo new` + Omni scaffold + strategies ported from the 10 repos' common shapes + publish under the release gate |

## Panic-certification pilot (177)

Two L0 kits were already at one src-level hit each; both hits read and
classified:

- `color-kit/src/lib.rs:21`: a doc-comment example (`.expect("opaque colours")`
  inside `//!` documentation), not executable code. **Certified: zero
  panicking calls in source.**
- `json-envelope/src/envelope.rs:84`: `StatusCode::from_u16(status).unwrap()`
  on a status the crate itself constructed from a constant set. **Certified:
  unreachable on all internal paths; carries a comment justifying it.**

Both stamps recorded here as the certification format: file:line, the hit,
the reachability argument, the verdict. dsp-core (126), salting (79), and
geo-kit (53) are the next targets and need per-crate passes, not a sweep.

## Ownership measurement (14/22)

CODEOWNERS files: 10/417 checkouts. The estate's ownership surface is
thin: with a single principal it is benign (22's honest note), but the
moment ownership diversifies, per-module CODEOWNERS is the mechanism; the
gap is now counted.

## Dispositions for the rest of batch 3

Deferred with evidence, not neglected: 152/157 (spec-drift and dead-law
detectors need a spec corpus pass), 161 (per-kit examples are per-repo
edits under leases), 175 (shared strategies crate: kit catalog checked,
no existing strategies crate; needs its own scaffolding pass), 180 (landed
today as SV-9..12), 192/193 (canon DSL and gate composition: highest
leverage, deferred on EP-3 until 191 and two sweeps exist), 194-200
(session templates, lease v2 blocked on #263, lane scheduler, caching,
runner SLO, infra claims: fleet-owner surfaces, filed via the SM-12 queue
where they are defects, otherwise scheduled).
