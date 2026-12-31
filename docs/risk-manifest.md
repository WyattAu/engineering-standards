# RM: per-crate risk tier manifests

> **Status: PROPOSED (v0.1.0, 2026-12-31).**
> **Version: v0.1.0.** First standard for declaring a crate's risk tier
> next to the code that carries it: the estate already classifies changes
> T1/T2/T3 in the fleet triage and gates CI tiers in rust-kit, but the
> classification lived in prose and session memory, not in a machine-
> readable file an offload wrapper or workflow could consult.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | T1, T2, T3 |
| Oracle | `ci-audit` cross-checks manifests against wired CI gates |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every crate directory in an estate repository that builds as its
own unit (workspace members, standalone crates). One manifest per crate,
named `RISK-MANIFEST.yml`, at the crate root.

Out of scope: workspace-level CI wiring (rust-kit tiers decide which shared
workflow runs), the fleet blast-radius triage that decides how much rigor a
*change* gets, and supply-chain manifests (`deny.toml`,
`supply-chain/imports.lock`).

## The failure this addresses

T1/T2/T3 exist in the fleet triage but not in the repo, so an offloaded
build (`offload-build.sh`) or a CI job cannot answer "what does this crate
owe?" without a human in the loop. Consequences on record: crates gated by
convention drift when a new workflow forgets the convention, and a T3 crate
(mirrors money, kernel, or concurrency-critical paths) can ship with only a
T1 gate because nothing mechanical tied the tier to the gates.

## Manifest schema

```yaml
# RISK-MANIFEST.yml — one per crate root
tier: T1 | T2 | T3        # required; the fleet triage tiers
rationale: string          # required; one sentence, names the risk
required_gates:            # required, non-empty; see gate mapping
  - fmt | clippy | build | tests | cargo-deny | miri | loom | fuzz | bench-delta
owner: string              # required; GitHub handle or team name
```

Field rules:

- `tier` is one of `T1`, `T2`, `T3` (uppercase, exact).
- `rationale` names the risk in one sentence ("money-path rounding",
  "kernel-facing", "docs rendering only"); a rationale that fits every
  crate is not a rationale.
- `required_gates` must equal the mapping in the table below; extra gates
  are allowed and listed, fewer are an audit failure.

## Gate mapping

| Tier | Minimum gates |
|---|---|
| T1 (research/offline tooling) | `fmt`, `clippy`, `build` |
| T2 (control-plane, risk surfaces) | T1 + `tests`, `cargo-deny` |
| T3 (hot-path, execution, money) | T2 + `miri`, `loom`, `fuzz`, `bench-delta` |

A tier never removes a gate it inherited; the mapping is additive by
construction. `bench-delta` means a benchmark job must run and stay within
the declared budget on gating paths.

## Requirements

Every requirement names its evidence class (MS-3): `GATE`, `TEST`,
`MEASURE`, `REVIEW`.

### Declaration

- **RM-1** (`REVIEW`) Every crate directory carries a `RISK-MANIFEST.yml`
  matching the schema above; a crate without one is treated as T2 by the
  audit (safe default, loud absence).
- **RM-2** (`REVIEW`) The `rationale` names the specific risk; the audit
  rejects rationales shared verbatim by more than one crate in a repo.

### Consultation

- **RM-3** (`GATE`) Offload wrappers (`offload-build.sh` and repo-local
  equivalents) read the manifest of the crate under build and run at least
  the mapped gates for that tier; skipping a mapped gate requires the
  operator override flag and prints the skipped gate.
- **RM-4** (`GATE`) CI consults the manifest: `ci-audit` cross-checks that
  the wired workflow actually runs each gate in `required_gates`, failing
  the check on missing gates or a tier/gate mismatch.
- **RM-5** (`TEST`) A change that edits a manifest must show the new gate
  set passing in the same PR (evidence: workflow run or offload log).

### Example

A small docs kit crate (`docs-search`-style, offline rendering, no
concurrency, no money):

```yaml
tier: T1
rationale: offline docs index builder; wrong output is cosmetic, not financial
required_gates:
  - fmt
  - clippy
  - build
owner: WyattAu
```

A bookkeeping crate with durable journals would declare `tier: T3` with the
full gate set, `rationale: money-path journal arithmetic`, `owner` naming
the responsible team.

## Audit rule

`ci-audit` reports per repo: crates missing a manifest (T2 default applied),
manifests whose gate set is below the mapping, and wired-but-unmanifested
gates. The audit is advisory until RM-4 flips it to a gate.
