# DS: dependency version discipline

> **Status: PROPOSED (v0.1.0, 2026-12-18).**
> **Version: v0.1.0.** Codifies the rules the Dec 2026 reqwest/axum
> unification campaign had to reconstruct after the fact; the oracle was
> built from that campaign's own findings.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `scripts/check-dep-splits.py` |

Paths in this document are relative to each sibling checkout under the
estate dev tree unless they name a file in this repository.

## Scope

In scope: every direct dependency pin in every estate Rust manifest
(`[dependencies]`, `[dev-dependencies]`, `[build-dependencies]`,
`[workspace.dependencies]`), and the feature matrices those pins carry.
Out of scope: transitive resolution (`Cargo.lock` - cargo owns that),
vendored dependency trees (`*/vendor/`), testbed manifests that never
compile in CI, and codebase-copy checkouts (`Tachyon-lru-pr`,
`tachyon-head-wt`), which inherit their upstream's pins when the PR
merges.

## Requirements

**DS-1 - Caret ranges only.** Shared dependencies are requested as
`"1"`, `"0.13"` - never exact `=` pins or bare patch pins outside
`Cargo.lock`. An exact pin mints a new (version, features) build key in
the shared target dir and is how families are born. Worked example:
`aileron/core/Cargo.toml:15` serde `"1.0.219"` vs the estate's `"1"` -
harmless today, a split waiting for lockfile drift.

**DS-2 - One major per family.** A dependency family has at most one
active requested major across the estate tree (for 0.x crates: one
minor, since 0.x minors are semver-breaking). Oracle:
`scripts/check-dep-splits.py` exits 1 on any split. Worked example: the
Dec 2026 campaign retired axum `0.7` ×6 repos and reqwest `0.12`
(141 manifests, 35+ repos) in one pass after the split accumulated for
months unnoticed.

**DS-3 - Canon inheritance.** New repositories take dependencies
through `[workspace.dependencies]` inherited from the OmniRust-template
canon matrix. Ad-hoc per-member feature matrices that diverge from the
workspace table are defects. Rationale: the template matrix is what
makes identical (version, features) keys - and therefore one shared-dir
build - the default for every new repo.

**DS-4 - hakari currency.** Any workspace carrying a
`workspace-hack` crate regenerates it when its feature set changes
(`cargo hakari generate`; `cargo hakari verify` gates). Worked example:
vane/trade-tester regens during the Dec 2026 campaign kept the
workspace-hack diff consistent with the aws-lc default flip.

**DS-5 - No long-lived dual-version shims.** Where an upstream estate
crate lags a major, a consumer may pin the legacy alias only with an
expiry comment and a filed release task on the upstream. Worked
example: kestrel `reqwest-legacy` (0.12) pending the oauth-toolkit
0.13-compatible release, filed 2026-12-18; `tls.rs:39` carries the
matching explicit-provider comment.

**DS-6 - Toolchain pin uniformity.** Estate repositories and
fleet-enrolled compile nodes (the M710q distcc board, hosting01, CI
images) pin the same toolchain channel and version. The toolchain is
part of the compile-cache key: a drifted node is a permanent sccache
miss and an artifact-compatibility hazard. Oracle: the toolchain sync
check gates fleet enrollment (ADR-0036 in os-core). Worked example:
the board's rust 1.100 exact-match requirement.
