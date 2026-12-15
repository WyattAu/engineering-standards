# AGENTS.md: obs-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Observability analytics plane (ADR-0027, layer L1): obs-sample (timestamped sample records, fixed-capacity ring views, nearest-rank reads with sample-count tiers, counter deltas, sampling adequacy) with the ADR-0028 law harness. Kit-freeze discipline: one crate fully done before the next. Created 2026-12-13.

| Registry | |
|---|---|
| area | infra |
| status | support |
| crates.io | none published |
| site | <https://obs-kit.wyattau.com/> |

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
