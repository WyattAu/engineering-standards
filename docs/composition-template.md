# Composition ADR template: introducing a composite crate from estate kits

> **Status: CURRENT (2026-12-31, ADR-0059 pilot).** Fill-in template for
> ADRs that compose existing estate kits into a new crate. Empty fields
> reject at review (ADR-0040 consumer gate, docs/layers.md ceiling rule).

```markdown
# ADR-NNNN: <composite-name>: <one-line contract>

- **Status**: Proposed
- **Date**: YYYY-MM-DD
- **Deciders**: Wyatt Au (<session or loop>)
- **Relates to**: ADR-0040 (consumer gate), docs/layers.md,
  ADR-0059 (template pilot), the ingredient kits' ADRs

## Context

<The gap: what the ingredient kits each do, what nobody owns between
them, and the estate-first search result. The contract sentence below
is the gate - "it bundles X and Y" rejects; a composite exists to
guarantee something no single ingredient does.>

## Decision

| Field | Value |
|---|---|
| Ingredient kits | <kit-a> <semver>, <kit-b> <semver> (crates.io, pinned) |
| Resulting contract | One paragraph: what the composite guarantees that NO single ingredient does. |
| Declared layer | L<n>: ceiling rule `layer >= max(layer(deps))` verified; same-layer and downward edges only (docs/layers.md rule 1) |
| Refusals | What the composite does NOT absorb (no second config path, no new transport, no indicator math that belongs to another kit). A composite that absorbs everything is a god-crate. |
| Non-duplication | The estate kit / canon search already performed (estate-first); why existing composites do not cover this |

### <Design note heading when a conversion/validation semantic needs recording>

<Record hard-won semantics here - the analysis that took test
iterations is cheaper to read than to repeat.>

## First consumer (ADR-0040 gate - mechanical)

| Field | Value |
|---|---|
| Consumer repo | <repo> (a repo, never a prompt or skill - prompts are not dependency edges) |
| The dependency edge | <crate path/manifest that gains the dep> |
| Landing loop | <the loop in which the edge lands; publish and edge land in the SAME loop or the kit is a gate finding> |

## Consequences

- [ ] Ceiling rule verified: estate-tiers.json entry + estate-wide layer gate green (estate-registries check_tiers)
- [ ] Consumer dependency edge landed (estate-audit sees the pin)
- [ ] Contract oracle green: conformance-kit golden fixture (`make contract` / `cargo test`)
- [ ] No ingredient API forked: the composite calls the kits, it does not copy them
```

Rules the template enforces:

1. **The contract sentence is the gate.** A composite exists to
   guarantee something between kits (conversion correctness, invariant
   composition, fixture-pinned behavior). "It bundles X and Y" is not
   a contract and rejects.
2. **Same loop or nothing.** ADR-0040's mechanical consumer test:
   the publish and the consumer's dependency edge land in one loop.
3. **Layer is declared, then verified.** Declare in
   `[package.metadata.layers]` and in `estate-tiers.json`; the
   estate-registries gate verifies against every edge in the meta-graph.
4. **The oracle is a fixture, not a vibe.** Cross-kit behavior is
   pinned by a conformance-kit fixture of kind `<composite>.<topic>.v1`.
