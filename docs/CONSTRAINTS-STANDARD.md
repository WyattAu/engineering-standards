# Constraints standard (CN-1..CN-10)

Status: proposed 2026-12-21, amended 2026-12-27 (CN-11, CN-12, ADR-0052) ·
index row: `STANDARDS-INDEX.md` · oracle: `No-oracle: manifest contract; a
checker is the planned gate.`

The rule this standard encodes: **a constraint that is not written in one
machine-readable place does not exist.** Every repo declares what it adopts
and what it forbids, and every line says how it is checked.

## The manifest

`CONSTRAINTS.md` at the repo root:

```markdown
# CONSTRAINTS

## Adopted canons
- `engineering-standards@<sha>`
- `spec-standards@<sha>`

## Invariants
- `INV-1` No floating-point money in decision paths. check: `grep -rn 'f64' src/money/` must be empty.

## Forbidden
- `FORBIDDEN-1` Network access in tests. check: `cargo test --offline` must pass.
```

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| CN-1 | One manifest per repo, at the root, named `CONSTRAINTS.md`. | REVIEW | one address beats a search |
| CN-2 | Adopted canons are pinned by commit sha, never a branch or a tag. | REVIEW | a branch pin is a moving target |
| CN-3 | Every line carries a check: a command with its pass condition, or the literal `review:` naming what a human verifies (SM-4). | REVIEW | an unchecked constraint is a wish |
| CN-4 | A line without a check is rejected in review. | REVIEW | the manifest is not a mood board |
| CN-5 | Invariant ids are `INV-N`, forbidden operations `FORBIDDEN-N`; ids are never reused after removal. | REVIEW | citations must resolve forever |
| CN-6 | Removing or weakening a line records the reason in the same commit. | REVIEW | the record of relaxing a rule is the valuable part |
| CN-7 | The manifest is the adoption record SM-10 measures: an adoption claim names the repo's `CONSTRAINTS.md` line. | REVIEW | adoption measured, not asserted |
| CN-8 | The manifest cites canon ids and never restates their rules (SM-1). | REVIEW | a second copy drifts |
| CN-9 | Pins are refreshed by a tool run, never by hand; a stale pin is a gate failure (the SC-11 pattern). | REVIEW | hand pins rot silently |
| CN-10 | Exceptions carry owner, expiry date, and reason on the exception line (SM-6), and fail closed when undeclared. | REVIEW | no global allowlist |
| CN-11 | A flaw found in an adopted canon during development is filed on the canon repo's issue queue before the turn ends, with a minimal repro; the manifest lists open flaws with their issue links; a fix upstream refreshes the pin (CN-9). | REVIEW (ADR-0052) | standards evolve from use, not only from surveys |
| CN-12 | New capability checks the kit catalog and estate tree first (dogfood-first); friction found while consuming an estate kit is filed per CN-11, not worked around; commits consuming estate code carry the `dogfooded <crate>` marker. | REVIEW (SM-13) | dogfooding is the flaw-discovery mechanism; silent workarounds fork substrate |

## Gate

Planned: `scripts/check-constraints.py`: every adopted pin resolves and is
current, every `check:` command is non-empty, ids are unique and never
reused. Until it exists the index row stays `declared`.
