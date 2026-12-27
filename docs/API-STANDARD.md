# API standard (AP-1..AP-10)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** First standard binding the estate's scattered API
> gates into one lifecycle.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `scripts/release-gate.py` (semver step) |

## Scope

In scope: the public API of every estate crate: what may be depended on by
code outside its own workspace. Out of scope: internal items (`pub(crate)`,
workspace-only), CLI flags, wire formats (wire-kit owns them), and endpoint
URLs (ENDPOINTS-STANDARD owns those).

## The rule this standard encodes

**A version number is a promise, and the estate keeps promises mechanically.**
`cargo-semver-checks` is the oracle for what "breaking" means; this standard
decides when the oracle runs, what it may refuse, and how APIs retire.

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| AP-1 | A crate at 0.x is experimental: its API may change freely, and consumers pin exact versions. | GATE (lockfile) | 0.x promise-keeping is not worth the ceremony |
| AP-2 | A crate reaches 1.0 only with three real consumers or a declared external contract (the EP-3 threshold applied to APIs). | REVIEW | a 1.0 nobody consumes is a promise kept to nobody |
| AP-3 | From 1.0 on, `cargo-semver-checks` runs in the release gate; it is advisory for one loop from 2026-12-27, then gated (AGENTS rule 3). | GATE (`scripts/release-gate.py`) | API breaks must fail before consumers see them |
| AP-4 | A breaking change never ships in a patch release; semver-checks is the arbiter of what counts as breaking. | GATE (semver-checks) | patch releases are where trust dies silently |
| AP-5 | Deprecation carries `#[deprecated(since = "x.y", note = "<replacement>")]`; the note names the replacement. | REVIEW | a deprecation without a path is a wall |
| AP-6 | Removal happens only in a major version, at least one minor cycle after deprecation, and lists the removed item plus its migration in CHANGELOG. | REVIEW | the removal record is what keeps consumers unblocked |
| AP-7 | Public item naming follows `docs/naming-convention.md`; that document owns names, this one owns lifecycles. | GATE (check-repo-crate-alignment.py) | SM-1: point, never restate |
| AP-8 | Error types implement `std::error::Error`; stable numeric codes come only from `error-codes` (L0) and its shims. | REVIEW | one code registry, or codes stop meaning anything |
| AP-9 | MSRV and feature-compatibility policy are owned by their gates (`check-msrv.py`, `check-features.py`); this standard adds nothing to them. | GATE | SM-1 |
| AP-10 | An API item is added at the lowest visibility that works (`pub(crate)` before `pub`); widening visibility is an API change and follows AP-4. | REVIEW | visibility is one-way; treat it that way from birth |

## Adopting

Append the index row (done), run the release gate on one kit crate to verify
the semver step, then graduate AP-3 to gated per AGENTS rule 3.
