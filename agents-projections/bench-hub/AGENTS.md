# AGENTS.md: bench-hub

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Benchmark result store + regression comparator (roadmap M-12 minimal): estate.data-enveloped records per (repo, commit), noise-floor compare (criterion 2%, iai 0.5%), exit 1 on regression. Created 2026-12-13 during the measurement-adoption wave.

| Registry | |
|---|---|
| area | infra |
| status | support |
| crates.io | `bench-hub` |
| site | <https://bench-hub.wyattau.com/> |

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
