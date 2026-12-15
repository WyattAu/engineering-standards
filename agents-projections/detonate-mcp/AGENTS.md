# AGENTS.md: detonate-mcp

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: MCP server: run unknown binaries in a maximum-hardening container; the safety profile is enforced server-side and cannot be parameterized away. Python (pyproject + uv), not a Rust crate. Registered 2026-10-26.

| Registry | |
|---|---|
| area | dx |
| status | support |
| crates.io | none published |
| docs tier | k |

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
