# AGENTS.md: sec-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Static security posture plane (ADR-0027, layer L0): sec-graph (typed trust/dependency graphs over math-kit's math-graph CSR: minimum attack path X-2, blast radius X-3, escalation surface X-4, common-cause correlation X-5, interdependent percolation X-7, k-core cascade thresholds X-8) with the ADR-0028 law harness. Created 2026-12-13.

| Registry | |
|---|---|
| area | infra |
| status | support |
| crates.io | `sec-graph` |
| site | <https://sec-kit.wyattau.com/> |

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
