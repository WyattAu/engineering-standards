# 0058: estate-wide layer gate: the meta-graph carries layers, the registries check enforces direction

- **Status**: Accepted (2026-12-31): operator instruction, centralization implementation session
- **Date**: 2026-12-31
- **Deciders**: Wyatt Au (operator instruction, 2026-12-31 session)
- **Relates to**: docs/layers.md (L0-L3 canon), ADR-0027 amendment (estate-tiers.json authority), ADR-0042 (meta-graph single source), ADR-0030 (CI-CORE), estate-registries `build.sh --check`

## Context

The layer model (docs/layers.md v1.0.0, 2026-12-27) defines L0-L3 and the
ceiling rule `layer(crate) >= max(layer(deps))`, and names two
authoritative sources: `scripts/estate-crates.txt` and
`scripts/estate-tiers.json`. Enforcement existed in exactly one place:
the `layer` job of the shared rust-kit workflow
(`.github/workflows/rust-kit.yml:670`), which runs
`scripts/check-layers.py` per calling repo. Three gaps followed from
that placement:

1. Repos that do not invoke the workflow have no layer enforcement at
   all; the `ci-consumption` audit finding that flags them is advisory.
2. `estate-tiers.json` was consumed by nothing outside CI callers, and
   the meta-graph (ADR-0042) carried estate dep edges but no layers, so
   "which layer is X" still required re-deriving from Cargo manifests -
   the EP-7 anti-pattern the graph exists to prevent.
3. Coverage was unmeasured. Measured 2026-12-31 (this change's first
   run): 305 crate repos in the meta-graph, 107 with at least one
   tiered member, 199 tier-coverage advisories, 14 edge-unresolved
   advisories, 0 direction violations. The tiers table also carried two
   schema strays (`aperture-vault` L3, `cuesheet-core` L0 as top-level
   keys outside the `tiers` object); repaired in the same change, table
   now 207 entries and schema-clean.

## Decision

1. **The join.** `estate-registries/tools/mk_graph.py` reads
   `estate-tiers.json` (sibling checkout; absent host = layers omitted,
   loudly) and records per crate repo: `crates` (member package names,
   aux dirs `fuzz|spikes|xtask|examples|tests|benches|target` excluded)
   and `layer` (ceiling over tiered members). Additive record fields;
   envelope kind and ver unchanged.
2. **The gate.** `estate-registries/tools/check_tiers.py` runs in
   `build.sh --check` (the hourly sys-check oracle): a repo whose
   declared layer is below a dependency's layer is a **FAIL**; tier
   coverage and unresolved edges are **ADVISORY**. The gate is
   read-only over generated data - no dev-tree walk, offline, deterministic.
3. **Staging and the flip criterion.** Coverage advisories gate only
   after the estate-review sweep registers the untiered set into the
   coverage-debt worklist and the count reaches zero; flipping staging
   is a one-line change (`advis` to `fails` in `evaluate`). Until then
   the number is visible in every hourly run - debt surfaced, not hidden.
4. **Non-duplication (EP-2).** The per-crate CI layer job stays
   authoritative for per-crate, transitive-resolved edges. The registry
   gate covers estate-wide declared-layer direction plus coverage -
   a different surface and a different failure class, not a mirror.
5. **Rejected options.** Cycle detection (Cargo forbids dependency
   cycles; a vacuous gate); deriving layers purely from edges
   (self-verifying, cannot violate the rule it encodes - declared tiers
   keep the check meaningful); gating coverage today (199 unclassified
   crates are canon-classification work under docs/layers.md, not
   enforcement).

## Consequences

- An upward estate dep in any meta-graph repo - including repos with no
  CI - fails the hourly sys-check with a `layer-direction` finding.
- Known false-positive class, declared: `workspace.dependencies` keys
  declared but unused by any member read as edges. Resolved by pruning
  the declaration, which is the correct hygiene anyway.
- The 199-crate coverage debt is now one number, surfaced hourly, with
  a defined flip criterion instead of an open promise.
- The graph answers layer queries directly (EP-7); consumers stop
  re-deriving layers from manifests.
- Crate addition/reclassification continues to flow through
  `estate-tiers.json` regeneration; the gate makes forgetting it loud.
