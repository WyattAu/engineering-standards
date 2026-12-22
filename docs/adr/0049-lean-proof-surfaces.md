# 0049: Lean proof surfaces: statement manifests, cascade budgets, trust inventories

- **Status**: Proposed (2026-12-22)
- **Date**: 2026-12-22
- **Deciders**: Wyatt Au (operator), drafted by agent
- **Relates to**: LEAN-PKG (`docs/lean-pkg.md`), LP-14..LP-17, ADR-0048 (proof elaboration isolation), `scripts/lean-statement-hash.py`, `scripts/lean-import-graph.py`

## Context

ADR-0048 made the proof layer a rebuild graph and set LP-9..LP-13. Three
gaps remained, each measured on the estate on 2026-12-22:

1. **The interface is not pinned.** A proof edit could change a theorem's
   statement inside the same file and nothing would notice until a
   downstream proof broke. There is no statement-level diff.
2. **The cascade has no budget.** `Morph.Core` is imported by 53 modules
   directly and rebuilds 215 of 333 modules transitively. LP-10 bounds a
   module's size but not its blast radius.
3. **The trust surface is prose.** `sorry` has a gate; `axiom`, `partial
   def`, `unsafe`, `@[implemented_by]` and `admit` do not. Measured:
   `clawdius-spec` has 3 axioms, `morph` has 2 partial definitions, and 5
   morph modules cascade over 100.

Additionally, LP-2 exceptions had no expiry: a toolchain pin could drift
from the baseline forever under an undated note.

## Options considered

1. **Status quo** (rejected): the gaps above are the measurements.
2. **Lean-only checks**: run `#print axioms` and `#check` inside CI to
   compare types. Strongest semantically, but it needs a Lean toolchain,
   so it cannot run on the workstation, in a pre-commit hook, or on any
   host where Lean is not installed.
3. **Source-level static checks plus a committed manifest**
   (recommended): hash statement text, compute the cascade from import
   lines, count the trust surface by pattern. Toolchain-independent,
   runs anywhere, and CI can add the Lean-level checks later on top.

## Decision

1. LEAN-PKG gains LP-14 (trust surface), LP-15 (layering), LP-16 (cascade
   budget), LP-17 (statement manifest).
2. `scripts/lean-statement-hash.py` is the statement-drift tool: it hashes
   the statement text of every declaration (comments and whitespace
   normalized, proof body excluded) into an estate.data manifest, and
   `--check` reports added, removed, and changed statements.
3. `scripts/lean-import-graph.py` gains `--cascade-budget`; the oracle
   gains `--cascade-budget` (default 100).
4. `check-lean-pkg.py` enforces LP-14..LP-17 and parses dated LP-2
   exceptions from `AGENTS.md`, failing closed after the date.

## Consequences

- A proof edit can no longer change a statement silently: the manifest
  diff names the declaration.
- The manifest is text-level. A rename appears as removed plus added,
  which is the correct signal (consumers must update), but a cosmetic
  reformat of a statement also drifts once. Regenerating the manifest is
  the acknowledgement.
- The cascade budget forces the aggregator unwind (LP-11) or an ADR: it
  cannot be satisfied by moving files alone.
- The trust inventory surfaces legitimate IO code (`partial def` in the
  driver), which now needs a one-line justification instead of silence.
- This decision is wrong if Lean gains per-declaration caching (cascade
  matters less) or if the manifest churns on unrelated edits (then hash
  the elaborated signature from CI instead, option 2).
