# 0052: consumers report flaws; canons triage on a loop (SM-12)

- **Status**: Proposed
- **Date**: 2026-12-27
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: STANDARDS-MODEL (SM-12), CONSTRAINTS-STANDARD CN-11,
  EP-8, SC-11, LOOP protocol

## Context

The estate's standards machine pushes well (canon -> projection -> pin,
SC-11; extraction, EP-3) but has no pull path: nothing obliges a repo that
hit a flaw in a canon while developing to report it upstream. Observed
asymmetry: this session found repo-lease unmanaged by chezmoi while it is
load-bearing for pushes, a flaw that would previously have died in one
session's memory. A standard whose consumers silently fork it locally
(accidentally, in comments or session habits) drifts the same way
hand-edited projections do, which CX-2 and SC-11 already call defects.

## Decision

Add SM-12 to STANDARDS-MODEL and CN-11 to CONSTRAINTS-STANDARD:

- **SM-12 (canon side):** every canon maintains its issue queue as a
  triage input to the loop protocol: flaws reported by consumers are
  triaged each loop, resolved by ADR + version bump + projection rebuild
  (SC-11), or closed with a reason. A flaw may not be silently ignored.
- **CN-11 (consumer side):** a flaw found in an adopted canon during
  development is filed as an issue on the canon repo before the turn ends,
  with a minimal repro; the repo's CONSTRAINTS.md lists open flaws with
  their issue links; a flaw fixed upstream refreshes the consumer's pin
  (CN-9).

The issue queue is the mechanism of record. No new worklist aggregate is
built until the issue queue shows volume (EP-3: three consumers before a
crate; the same discipline before a tool).

## Consequences

- Standards evolve from use, not only from surveys; the pull path exists.
- Canon repos gain one triage duty per loop; the loop protocol already
  has the slot for it.
- Filing before turn-end reuses the DL-10 discipline (work is committed,
  not parked).

## Alternatives

- A central flaw worklist in estate-registries now. Rejected: aggregate
  tooling before evidence of volume; the issue queue already works.
- Voluntary reporting. Rejected: the observed failure is exactly that
  flaws die in session memory; voluntariness is how we got here.

## Amendment (2026-12-27): dogfooding policies of code repos

The loop has two halves: report flaws (SM-12/CN-11) and surface them by
consuming the substrate. Added SM-13 (STANDARDS-MODEL v0.3.0) and CN-12
(CONSTRAINTS-STANDARD): code repos dogfood the kit catalog and estate
crates first (the standing dogfood-first policy, now with a loop duty:
friction is filed under CN-11, not worked around silently); commits
consuming estate code carry the `dogfooded <crate>` marker so consumption
is greppable; a kit with no consumers is a decomposition candidate
(ADR-0046, PATTERN-CORE R1). Consequence: kit owners receive friction
input each loop instead of after a survey.
