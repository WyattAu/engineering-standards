# 0048: Proof elaboration isolation: interface/proof split and shared proof packages

- **Status**: Proposed (2026-12-21)
- **Date**: 2026-12-21
- **Deciders**: Wyatt Au (operator), drafted by agent
- **Relates to**: LEAN-PKG (`docs/lean-pkg.md`), LP-9..LP-13, ADR-0041 (kit crate semver), `clawdius-spec` extraction, `morph`

## Context

The estate is Lean-heavy and proof-heavy, and its Rust modularization pattern
(small crates, pinned dependencies, a kit catalog, one implementation many
consumers) has no Lean equivalent beyond packaging. LEAN-PKG v0.1.0 fixed the
package model (metadata, toolchain pin, zero-sorry gate, postulate inventory,
claim pins). It says nothing about the fact that a Lean build re-elaborates at
**module** granularity: editing any line of a module re-elaborates it, and any
change to its olean invalidates every transitive importer. Proof irrelevance is
a property of the logic, not of Lake's content-hash invalidation, so the build
cannot see that only a proof term changed while its statement stayed identical.

Measured 2026-12-21 with `scripts/lean-import-graph.py` and the extended
`scripts/check-lean-pkg.py`:

| Fact | Measurement |
|---|---|
| `clawdius-spec` | 23 modules, 0 internal import edges: every edit re-elaborates one module |
| `game-spec` | 3 modules, 3 edges, worst cascade 2 |
| `morph` | 333 modules, 692 edges, 6 external dependency roots |
| `morph` worst cascade | `Morph.Core` change rebuilds 215 modules (65% of the package) |
| `morph` module size | 80 modules over 400 lines, 38 over 800, 9 over 2000 |
| `morph` proof layer | 32 modules, 40,581 lines, 23 over 400 lines, 7 over 2000, worst `Morph.Proofs.Branch.LoopBodyRun` at 4466 |
| `morph` leak direction | 28 imports where a non-proof module imports a proof module |
| `morph` aggregator reuse | 78 proof imports of aggregator modules |
| `morph` cross-domain | 1 proof import across domains (`BorrowHeap.Agreement` -> `Memory.Safety`) |

Shared proofs already exist at the package level: `clawdius-spec` is consumed
by `clawdius`, `clawdius-driver`, and `clawdius-maint`, all pinned to `v0.2.0`.
`game-spec` has no consumer yet. The two ends of the design space are already
in production: `clawdius-spec` is an island architecture (maximum isolation,
duplication by doctrine), `morph` is a deep DAG (maximum sharing, maximum
cascade).

## Options considered

1. **Status quo plus careful proof writing** (rejected): the measurements
   above are the result of exactly that. Care does not survive 40k lines.
2. **One monolithic proof package**: maximum lemma reuse, but a change near
   the root re-elaborates most of the package, and a statement collision
   (the `ResourceLimits` case that motivated LP-5) is structural.
3. **Import-free islands everywhere**: the `clawdius-spec` doctrine applied
   fleet-wide. Perfect isolation and zero cascade, but every cross-cutting
   fact is restated, which is acceptable for self-contained specs and hostile
   for compiler soundness proofs that share a semantics.
4. **Layered isolation plus published proof packages** (recommended): split
   each domain into an interface module (definitions and statements) and
   proof modules (leaves), and publish proofs needed by two or more repos as
   tag-pinned Lake packages.

## Decision

1. LEAN-PKG gains LP-9..LP-13 (`docs/lean-pkg.md`):
   - LP-9 interface/proof split: proof modules are never imported outside the
     proof and test layers.
   - LP-10 module budget: 400 lines for a proof module, 800 for any module.
   - LP-11 import minimality: no umbrella imports, aggregators are capstones,
     no cross-domain proof imports.
   - LP-12 affected-set CI plus a `.lake` olean cache keyed on the toolchain
     pin and `lake-manifest.json`.
   - LP-13 shared proofs are published packages: `<domain>-spec` or
     `<domain>-proofs`, README consuming section, `v` tag pins, Reservoir when
     public, catalog in `lean-pkg.md`.
2. `scripts/lean-import-graph.py` is the canonical graph and affected-set tool
   (stdlib only, no Lean toolchain needed).
3. `scripts/check-lean-pkg.py` is the oracle for LP-7 and LP-9..LP-13.
4. `morph` is the first adoption target. `clawdius-spec` already satisfies the
   isolation requirements by structure (0 edges) and needs only LP-12 CI and a
   consuming section on `game-spec`.

## Consequences

- A proof edit builds one module instead of a subtree. CI time becomes
  proportional to the change, which matters most where Lean cannot run locally
  (the workstation janitor kills Lean processes; builds offload or run in CI).
- A statement change is a breaking change and rebuilds downstream. That is the
  intended cost: the interface is the claim surface.
- Interface modules are maintenance. A domain that changes its statements
  often pays for the split twice.
- The olean cache is only sound under an identical toolchain pin and dependency
  revs. Cache reuse across drifted pins would be silent unsoundness, so the
  key includes both.
- This decision is wrong if Lake gains per-declaration caching, or if measured
  elaboration becomes cheap relative to CI overhead. Both would retire parts
  of LP-10/LP-12; the measurements above are the baseline to compare against.
- Follow-ups: `morph` affected-set CI and proof-layer split; `game-spec`
  consuming section; Reservoir indexing measured at the next estate review.
