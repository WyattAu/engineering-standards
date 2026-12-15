# AGENTS.md: kiln

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: The Rust commerce engine behind KP and Homebite (real-time, food-ops, multi-brand): ecom-* crates (auth/core/db/email/fulfilment/http/identity/import/mcp/notify/realtime/wallet/worker), keel-* compliance/landed-cost/pools/schedules, ops-* services. 22 in-repo crates; publishes pending. Added 2026-12-11; description corrected 2026-12-12 against the README (the first note was written sight-unseen).

| Registry | |
|---|---|
| area | app |
| status | core |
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
