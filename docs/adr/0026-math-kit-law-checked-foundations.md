# 0026: math-kit — mathematical foundations with law-checked abstractions

- **Status**: Accepted
- **Date**: 2026-11-30
- **Deciders**: Wyatt Au
- **Relates to**: docs/ROADMAP.md (Part 6, M-items), type-kit (exact
  arithmetic), algo-kit (compensated summation), A3 (Lean proofs)

## Context

Mathematical structure is re-derived ad hoc across the estate: monoids
hidden in accumulator loops, categories implicit in composition chains,
graph algorithms on untyped adjacency vectors. The usual Rust "ADT kit"
approach ships data shapes without the laws that make the shapes
meaningful, which produces exactly the approximations and workarounds
this kit exists to end: code that composes by convention, not by
verified algebra.

## Decision

1. **math-kit is the estate's mathematical foundations kit**, L0 leaf.
2. **Laws are the API.** Every abstraction ships its laws as executable
   tests alongside the trait: associativity for semigroups, identity
   for monoids, inverses for groups, distributivity for rings and
   semirings, composition and identity for categories. A trait without
   its law harness does not merge.
3. **Honesty about guarantees.** Rust's type system cannot prove laws
   for arbitrary implementations; the kit's guarantee discipline is:
   (a) construction-based witnesses where structure makes the property
   true by construction (sealed traits implemented only by verified
   combinators — an injective morphism exists only as a composition of
   known-injective ones); (b) law harnesses that property-test every
   instance over its sample domain; (c) A3 Lean proofs for the
   properties whose failure modes testing cannot reach. Claims state
   which tier backs them; no tier, no claim.
4. **Exactness over approximation where the algebra allows**: monoid
   and group operations compose associatively by law, so reassociation
   is a correctness-preserving optimization the kit may perform; float
   operations that cannot honor their laws (naive f64 addition is not
   associative) are excluded from law-carrying abstractions and routed
   to algo-accum's compensated forms or type-kit's exact fixed-point.
5. **First crates**: `math-cat` (categories, morphisms, injective
   witnesses, the algebraic hierarchy) and `math-graph` (typed graph
   theory: CSR layout, vertex/edge invariants, reachability with
   proofs). Extending the hierarchy (rings, lattices, order theory)
   follows the same law-first review.

## Consequences

- Estate code that needs "an accumulator" or "a composition" can pick a
  law-checked abstraction and inherit its algebra: reassociation,
  batching, and parallel splits become correctness-preserving
  transformations rather than refactors with fingers crossed.
- The kit grows slowly: every new concept carries laws, witnesses, and
  a statement of which proof tier backs the claim. A concept whose laws
  cannot be stated is not in the kit.
- Category-level reasoning stays honest: the kit models specific
  categories (functions, verified morphism DSLs, typed graphs), not
  "a Category" whose laws are asserted but unverifiable.
