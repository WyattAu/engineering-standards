# AGENTS.md: competition-scout

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Automated competition and leaderboard venue scout: SQLite-backed, runs daily. Shell, not a Rust crate. Not cloned locally at registration. Registered 2026-12-04 (council D5 bulk registration). Status corrected to personal 2026-12-10 (audit sweep A follow-up): a 200-line local automation script with a hardcoded home-dir DB path, no tests; no gate owed.

| Registry | |
|---|---|
| area | dx |
| status | personal |
| crates.io | none published |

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
