# AGENTS.md — authbox

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: OIDC decision-shadow sidecar over oauth-toolkit + accessctl + auditlog. UNPUBLISHED, and the crates.io name is taken by an unrelated project (authbox 1.1.6, a general auth framework), so publishing needs a rename first. Registered so the repo stops reading as missing.

| Registry | |
|---|---|
| area | auth |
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
