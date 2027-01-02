# 0060: layer coverage measures published crates; workspace members are discovered

- **Status**: Accepted (2027-01-02): operator instruction, continuation session
- **Date**: 2027-01-02
- **Deciders**: Wyatt Au (operator instruction, 2026-12-31 / 2027-01-02 sessions)
- **Relates to**: ADR-0058 (estate-wide layer gate), ADR-0042 (meta-graph single source), docs/layers.md (estate-internal = published crates)

## Context

ADR-0058's coverage advisory counted every meta-graph `kind: crate` repo
with no `layer`. The first run reported 199 tier-coverage advisories
(197 after the 2026-12-31 worklist registration) and they were read as
"canon-classification debt" to be worked per crate.

Measured 2027-01-02 (this change's first pass):

- **0 of the 197 untiered repos contain a crate in
  `scripts/estate-crates.txt`** (178 published crates), and all 178
  published crates were already in `scripts/estate-tiers.json` (208
  entries incl. 30 reserved/planned names). Published coverage was
  already complete; the advisory count was not classification debt.
- Root cause in `estate-registries/tools/mk_graph.py`:
  `package_names()` scanned the root manifest, one-level child
  manifests, and the nested Forgejo workspace dir, but not
  `[workspace].members` - so workspaces with `crates/<name>` members
  (polyfont, crawlkit, plychart, aperture-vault, suture, skygauge,
  fleet-kit, eventbusd) recorded `crates: []` and `layer: None`.
- `cargo_estate_deps()` read only the root manifest, missing
  member-manifest edges (e.g. skygauge's `sg-score` → `ohlcv-kit`) and
  matching dep names against repo directory names instead of estate
  crate names (vendored forks `tokio`, `regex`, `tauri`, `quinn` and
  pgrust's internal members were counted as estate edges once package
  names were used).
- `[workspace.dependencies]` keys were counted as edges even when only
  a member's `[dev-dependencies]` referenced them - the false-positive
  class ADR-0058 declared (bt-engine L0 → bar-store-kit L2 was exactly
  that: a dev-dependency).

## Decision

1. **Coverage scope is published crates.** docs/layers.md scopes the
   layer model to crates published under the WyattAu crates.io owner.
   `check_tiers.py` reads `scripts/estate-crates.txt` and reports a
   `tier-coverage` advisory per repo for published member crates
   missing from `estate-tiers.json`. Private workspaces, apps, and
   templates are outside the layer model and are not coverage debt.
2. **Workspace member discovery.** `mk_graph.py` resolves
   `[workspace].members` (globs, `exclude`, auxiliary dirs
   `fuzz|spikes|xtask|examples|tests|benches|target` skipped) from the
   root or nested Forgejo manifest, plus nested path crates
   `crates/<name>` even when not declared as members (proc-macro
   companions), plus one-level child manifests.
3. **Dependency harvesting.** Per-manifest `[dependencies]`,
   `[build-dependencies]` and target-scoped equivalents across all repo
   manifests; `[dev-dependencies]` exempt (docs/layers.md rule 3);
   `[workspace.dependencies]` is a declaration table and counts only
   through a member's runtime/build reference. Estate-internal names
   are the layer model's universe: `estate-tiers.json` keys ∪
   `estate-crates.txt` (fallback: dev-tree package names, loudly,
   when the sibling checkout is absent).
4. **Worklist.** `mk_debt.py`'s `tier_coverage` reports published
   crates missing from the tiers table (`count`) and published crates
   absent from the meta-graph (`not_in_meta_graph`).
5. **Staging unchanged.** Direction is FAIL; coverage and unresolved
   edges are ADVISORY. The ADR-0058 flip criterion (one-line `advis`
   → `fails` in `evaluate`) is unchanged.

## Consequences

- Measured after the change: graph 445 repos, **542 estate dep edges**
  (was 477), **131 layered repos** (was 107); `check-tiers`: 305 crate
  repos, 131 tiered, **178/178 published crates layered, 0 direction
  findings, 0 advisories**; `./build.sh --check` green; 42 registry
  unit tests (new `test_mk_graph.py` discovery tests + published-scope
  coverage tests).
- The 197-repo "tier-coverage debt" dissolves: no published crate is
  untiered. The worklist `tier_coverage.count` is 0.
- Member-manifest edges are now visible to the direction gate
  (skygauge → fetch-kit, ohlcv-kit; fleet-kit → eventbus-kit,
  fetch-kit; eventbusd → eventbus-kit, healthkit, obs-sample,
  percentile-kit, shutdown-kit, telemetry-init) and the
  workspace.dependencies dev-only false-positive class is gone
  (bt-engine estate_deps is now empty).
- 7 published crates map to no Cargo manifest in the dev tree
  (`aperture-vault`, `leptos-derive`, `ply-viz`, `plycharts`,
  `resilient-fetch`, `suture-git-bridge`, `typed-id-new`) - a
  checkout-coverage fact surfaced in the worklist, not a layer gap.
