# 0041: kit crate semver: 0.x minors break, 1.0 is earned

- **Status**: Proposed
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (pending)
- **Relates to**: ADR-0031 (kit release cadence, the CI-tag analog),
  ADR-0037 (namespace reservations), ADR-0040 (kit consumer cap),
  estate-audit pin drift, the rust-kit `semver` job

## Context

This answers estate-kit-mapping open question 1 ("confirm the intended
consumer cadence before pinning January integrations"). The measured
state, 2026-12-15: enforcement already exists (the rust-kit `semver`
job runs cargo-semver-checks with estate-siblings cloning); consumption
is split by de-facto consumer class (estate-integration exact-pins,
product repos consume caret ranges, skygauge consumes `fetch-kit "0.2"`
for its January plan); versions cluster pre-1.0 (fetch-kit 0.2.4,
bar-store-kit 0.3.0, shutdown-kit 0.3.3, analytics-kit 0.2.0, most
Dec-2026 kits at 0.1.0) with exactly one 1.x crate (decimal-money
1.1.2). What is missing is the policy that says what a bump means, so
that a caret pin is a promise the estate knows it is making.

## Decision

1. **Pre-1.0: `0.MINOR.PATCH`, breaking = MINOR.** The Rust 0.x
   convention is the contract: a caret range `0.2` promises
   compatibility within MINOR 2, so breaking changes bump MINOR and
   PATCH carries fixes and additive surface. This is not new
   behaviour; it codifies what fetch-kit 0.2.x already does.
2. **Consumer classes are fixed.** Consumer suites exact-pin (`=`):
   that is what makes them proofs the published artifact composes.
   Product repos consume caret minors: drift with the published
   version is the audit's business, not the product's. Holds go in
   `pins_held` with a reason, as today.
3. **1.0 is earned, not scheduled.** A kit graduates to 1.0 when (a) a
   consumer suite exact-pins it (`core` status) and (b) one full loop
   passes without a breaking change. Post-1.0, breaking changes bump
   MAJOR, and the rust-kit `semver` job is the mechanical gate.
   Pre-1.0, the caret contract plus the audit's max-stable drift check
   police the boundary; cargo-semver-checks runs but breaking deltas
   surface as findings, not failures.
4. **Every breaking bump gets a CHANGELOG entry** naming what broke and
   the migration path, mirroring ADR-0031's rule for `kit-v` tag moves.
   The estate's two version systems (workflow tags, crates) say the
   same thing in their own currencies.

Rejected: 1.0-everything-now (version inflation; locks surface before
it is stable, and 1.x breakage is a MAJOR churn the kit counts cannot
absorb); breaking-in-PATCH pre-1.0 (lies to every caret consumer by
definition); exact-pin-everything (turns every publish into 200 pin
bumps; the drift-and-hold mechanism exists precisely to avoid that).

## Consequences

- The skygauge January integration plan can pin caret minors today
  (`atomic-write-kit "0.1"`, `tape-kit "0.1"`, and so on) knowing the
  promise the pin makes; open question 1 is closed.
- 1.0 becomes a signal a consumer can act on: exact-pin and stop
  worrying until a MAJOR lands.
- The `1.0 is earned` rule gives ADR-0040's consumer cap a natural
  completion path: kit gains consumer, consumer pins exact, loop
  passes clean, kit is 1.0 and `core`.
- cargo-semver-checks findings on 0.x crates stay advisory; graduating
  a kit to 1.0 flips its semver job from advisory to gating, per
  AGENTS.md contract 3.
