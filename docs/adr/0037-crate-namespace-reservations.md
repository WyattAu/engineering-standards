# 0037: crate namespace: reservations, squats, and the rename policy

- **Status**: Accepted
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (operator instruction, 2026-12-15 session)
- **Relates to**: ADR-0015 (commits are a gated contract), ADR-0024
  (enc-kit), ADR-0025 (pipe-kit), ADR-0031 (kit release cadence),
  ADR-0038 (llm-kit/eval-kit), ADR-0039 (fleet control plane)

## Context

crates.io names are global and first-come. The estate's naming is flat
(`fetch-kit`, `civil-date`, `decimal-money`), and the established
convention already accepts repo-name ≠ crate-name: the `money` repo
publishes `decimal-money` 1.1.2, `enc-kit` publishes `enc-fixed` and
`enc-sbe`, `executor-kit` publishes `exec-core`/`exec-driver`/
`exec-compat`, and `math-kit` publishes `math-cat`/`math-graph`
(estate.yml, 2026-12-15). Collision renames already happened three
times: `http-kit` renamed its crate `estate-http-kit` on 2026-12-11
after a third party took the `http-kit` name (estate.yml note at the
`http-kit` entry), `engine-core` publishes as `estate-engine-core` for
the same reason, and `money` publishes as `decimal-money`.
`executor-kit` also publishes `exec-macros`, `exec-tls`, and `exec-ops`.

The exposure is real and measured. The name `math-kit` itself is held on
crates.io by an unrelated 2.0.0 crate with no repository field (live
check, 2026-12-15) - the brand cannot exist as a crate name. And the
audit had a structural blind spot: `crates:` lists hold *published*
names only (an unpublished claim is an error), so a repo's intent to
publish had no manifest home and no gate. A collision is discovered at
the first `cargo publish` - the latest possible, most expensive moment.
A planned name pinned by a consumer resolves fine against a foreign
crate, so even the pin-drift path stays silent.

Baseline scan, 2026-12-15 (crates.io API, UA-polite, per-name GET for
every manifest-declared name and every kit-branded repo name):

- Declared names (`crates:` lists): 305. Of these, 302 are in the
  account's 316-crate published set, and **zero are foreign** - the
  namespace of *published* estate crates is clean. 20 account crates
  carry an empty `repository` metadata field (hygiene: ownership is
  invisible on crates.io's side; one Cargo.toml line each fixes it, and
  that gap is exactly what makes ownership checks guess). Three
  declared names - `bench-hub`, `bt-engine`, `redis-kit` - were not on
  crates.io at all: intent declared under the published-only key, which
  is the audit's oldest error class and this ADR's first migration
  (all three moved to `crates_planned:` in this commit).
- Kit-branded unpublished names (repo names ending kit/core/engine with
  no published crate) plus candidate names from ADR-0038/0039: 54
  names, of which **13 are foreign-held** - including estate brands:
  `crawlkit` 0.5.0 (launcher-rs), `engine-core` 0.1.2 (kenga-ai),
  `http-kit` 0.9.0, `git-kit` 0.0.22, `cachekit` 0.8.0 (OxidizeLabs),
  `obs-kit` 0.2.1, `testkit` 0.2.2, `os-core` 0.2.0, `aether-core`
  0.1.5, `origami-core` 0.8.1, `cli-kit` 0.1.11, `math-kit` 2.0.0, and
  `fleetd` 0.0.0 - the last of which is why ADR-0039 publishes its
  daemon as `fleet-daemon`. The 41 free names include every name this
  decision batch commits to: `llm-kit`, `eval-kit`, `fleet-kit`,
  `schema-kit`, `plugin-kit`, `provenance-kit`.

## Decision

1. **`crates_planned:` is the reservation of record.** A repo that
   intends to publish a not-yet-published crate declares the name under
   `crates_planned:` in its estate.yml entry. Rules: unique across
   repos, disjoint from `crates:`. The audit checks every reservation
   online: free → silent; already published under the account → error
   (move it to `crates:`); held by another owner → **debt**, graduating
   to **error** after one loop (the `NAMESPACE_KIND` constant and its
   pinned self-test make the flip deliberate, per AGENTS.md contract 3).
   Offline runs report the names as unverified instead of lying by
   silence.
2. **Reservation duty travels with decisions.** Any ADR that names a
   future crate (ADR-0038: `llm-kit`, `eval-kit`; ADR-0039: `fleet-kit`)
   lands the reservation in the same commit as the repo's manifest
   entry. No reservation, no publish.
3. **Collision policy: rename before first publish.** A foreign-held
   name under an active reservation is a rename order, with the
   replacement recorded in the repo's `notes` (`money` →
   `decimal-money` is the precedent). No placeholder publishes to hold
   names: an empty crate held to deny others is debt on the estate's
   supply-chain posture, not an asset, and detection already runs in
   the audit.
4. **Repo names are brands, not reservations.** The 54 kit-branded
   names above are not bulk-reserved; reservations follow declared
   intent only. `math-kit` needs no action: the repo publishes under
   `math-cat`/`math-graph` and loses nothing but the brand.

Rejected: bulk-reserving every repo name (277 unpublished repo names as
of 2026-12-15 - reservations for names never intended as crates: noise
that trains the gate to be ignored); an `wau-`/`wyattau-` prefix for all
future crates (breaks the established short names and reads as vendored
third-party); doing nothing (publish-time discovery - the exact failure
`math-kit` demonstrates).

## Consequences

- Name collisions surface at manifest-edit time, not publish time; the
  cheapest possible moment to fix them.
- The 20 account crates with an empty `repository` metadata field get
  one Cargo.toml line each on their next publish; until then, ownership
  is invisible on crates.io's side and every external ownership check
  has to guess - the exact gap this ADR's first scan fell into.
- The audit's crates.io request volume grows by one GET per reservation
  per online run - reservations are a handful of names, well inside the
  UA-polite budget, and `unknown` network states never punish.
- The 2026-12-15 baseline above is the reference point: any *new*
  foreign hit under an estate-relevant name after this date is either a
  reservation the gate flagged (expected) or a brand loss to reassess.
- `check-adr.py` numbering stays dense from 0037 onward; a withdrawn
  draft may leave a hole, which the gate reports without failing.
- The debt→error graduation for foreign hits landed at Round 46's
  opening (2026-12-16), after the Round 45 advisory cycle ran with zero
  findings across eight online reservation verifications.
