# 0046: the unit ladder: module, package, crate, repo

- **Status**: Proposed
- **Date**: 2026-12-21
- **Deciders**: Wyatt Au (agent-drafted; ratification pending)
- **Relates to**: `docs/layers.md`, `estate-registries` EP-3, PATTERN-CORE R1,
  OMNI-CORE 3

## Context

The estate asks "should this be a module, a crate, or a repo" in every
scaffolding session, and answers it differently each time. `docs/layers.md`
defines the L0-L3 layers of a crate but not the units above and below a crate.
EP-3 gives the extraction threshold for duplicated code, not for units. The
module-governance skill is guidance, not canon, and a skill cannot settle a
question that recurs at every repo scaffold.

## Decision

`docs/layers.md` rule 6 states the ladder and the promotion criteria: module
(boundary inside a crate), package (Cargo.toml unit, unit of build and test),
crate (published unit, unit of reuse), repo (unit of CI, release, and
consistency). A unit moves up only when the owning concern changes: module to
package on its own build/test boundary, package to crate when EP-3 fires
(>= 3 consumers, understood variation, kit catalog checked), crate to repo when
CI or release cycle diverges. A crate with one consumer is refused (R1).

## Consequences

- Scaffolding questions have one address and one answer.
- Speculative crates become review findings, not judgment calls.
- monorepo-first is preserved: extraction is the exception, not the default.
- The ladder is stated once; skills route to it instead of restating it.

## Alternatives

- Leave it to the module-governance skill. Rejected: advice without an address
  drifts, and the question is structural.
- Put it in STANDARDS-MODEL.md. Rejected: that canon governs standards, not
  code units.
