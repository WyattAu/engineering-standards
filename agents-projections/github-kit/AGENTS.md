# AGENTS.md — github-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: Estate MCP GitHub server: repos, issues, PRs, actions, code search over the GitHub REST API - one Rust binary, no npx/docker, no mid-session restarts (replaces github-mcp-server, whose restarts churned the tool catalog).

| Registry | |
|---|---|
| area | dx |
| status | infra |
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
