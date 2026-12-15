# AGENTS.md: input-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Toolkit-neutral text-composition semantics (L1): IME preedit state machine, grapheme-cluster caret mapping for all four platform cursor units (Win32/macOS/web UTF-16, Wayland/X11 bytes), dead-key composition. no_std + alloc, zero estate deps. The gap was measured, not assumed: no crate in the ledger provided composition semantics. Published 2026-10-18 with a consumer already in place per ADR-0005; the composing suite recorded the a11y-kit `busy`-state gap.

| Registry | |
|---|---|
| area | ui |
| status | core |
| crates.io | `input-kit` |
| site | <https://input-kit.wyattau.com/> |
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
