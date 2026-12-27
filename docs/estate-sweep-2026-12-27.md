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
