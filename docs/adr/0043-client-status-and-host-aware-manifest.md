# 0043: estate.yml tracks client work and local-only experiments

- **Status**: Accepted (operator directive, proceed-all 2026-12-15;
- **Date**: 2026-12-15
  implemented same day via the existing FORGEJO_ONLY downgrade -
  simpler than host-aware fetch_repos, same exit-1 contract; the
  `host:` field is deferred until Forgejo repos need live validation)
- **Relates to**: ADR-0042 (meta-graph single source),
  `scripts/estate-graph-reconcile.py` (the divergence report this
  classifies), estate.yml manifest schema

## Context

The graph-vs-manifest reconcile (2026-12-15) surfaced 26 repos in the
dev tree but absent from the manifest of record, in three classes:

1. **Client work (16)** - Forgejo repos under upstream orgs
   (QuestHive, BlocMarket, Aether, Rankhub, suture, joshkad) and
   `wyatt_admin` utilities (estate-marketing, estate-telegram,
   estate-watch, keel-schedules, loops, kilnplatform-site,
   FlutterFolio, market-intel). Real, active, upstream-owned.
2. **Local-only experiments (9)** - no `origin` remote: the wasm port
   forks (rmcp-wasm, sqlx-core-wasm, sqlx-macros-core-wasm,
   tokio-wasm, tachyon-plugins), ebayphone, estate-spread-audit, src.
3. **Manifest gaps (1)** - `fetchkit`, a published WyattAu GitHub crate
   (kind=crate), unregistered in the manifest.
4. Reverse drift (2): `mmo-server-challenge`, `tmp-push-probe` are
   manifest entries with no local checkout.

The manifest cannot register class 1 today: `STATUSES` has no status
for upstream-owned client work, and `fetch_repos` validates against
GitHub, which cannot see Forgejo-hosted repos - registering them as-is
would fail the audit (exit 1, missing repo).

## Decision

1. `STATUSES` gains `client`: upstream-owned client work tracked for
   inventory, never published as estate crates.
2. Manifest entries gain an optional `host: forgejo` field;
   `fetch_repos` becomes host-aware (GitHub default, Forgejo for
   `host: forgejo`) using the existing Forgejo token path.
3. Register class 1 as `area: app`, `status: client`; class 2 as
   `area: research`, `status: dormant` (or `personal` for the private
   ones); `fetchkit` immediately as its honest `core`/`support` status.
4. Reverse drift: retire `tmp-push-probe`; confirm
   `mmo-server-challenge` is intentionally unshared or re-clone.

## Consequences

The manifest becomes the single inventory for every checkout class,
the reconcile report drains to zero, and estate-audit's exit-1
contract is preserved (host-aware validation keeps Forgejo repos
verifiable). Audit runtime grows by the Forgejo calls; the
`--offline`/cache path already exists.
