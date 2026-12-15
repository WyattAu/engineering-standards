# AGENTS.md: tui-actions

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Terminal input layer (L2): chord parsing, modal mode stacks, conflict and unbound-key detection, help rows derived from the live keymap. Consolidates the keymaps hand-rolled in kestrel-tui, suture-tui and aileron. Added 2026-10-18.

| Registry | |
|---|---|
| area | ui |
| status | support |
| crates.io | `tui-actions` |
| site | <https://tui-actions.wyattau.com/> |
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
