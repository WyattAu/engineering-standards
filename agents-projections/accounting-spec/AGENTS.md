# AGENTS.md — accounting-spec

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: The formal specification and Lean 4 proofs for the accounting estate's core algebra. The posting algebra, balance conservation, reversal cancellation (Theorem 4.1 — the theorem ledger-pg 0.2.0's double-flip violated), rounding sum-to-gross, and hash-chain tamper detection stated. Lean 4 core only — no mathlib — because the algebra is linear integer arithmetic that omega proves. Stated theorems with documented sorry: reversal_sum_negates, posting_sum_append, trial_balance (need mathlib ring), tamper_detection (needs symbolic SHA model). Created 2026-10-28 from the iteration loop: research papers, find the cutting edge, implement in spec, adjust the proof. Verified 2026-10-29 (the estate review): the module compiles via lake env lean, 4 of 15 theorems sorried as documented, and lakefile.toml lacks a default build target (lake build builds nothing; add one before relying on CI).

| Registry | |
|---|---|
| area | research |
| status | core |
| crates.io | none published |
| docs tier | s |

**Canon**: validation ladder and invariants live in engineering-standards/
AGENTS.md; fleet rules in ~/.config/opencode/instructions/; key pattern
in the estate-keys skill. Dogfood before writing: `gh search code --owner WyattAu`.
<!-- gen-agents-md v1 managed: end -->

<!-- hand-authored: preserved on regeneration -->
## Hard rules

- (repo-specific rules; what would break if an agent ignored them?)

## Known traps

- (lessons that cost real debugging time)
<!-- end hand-authored -->
