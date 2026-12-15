# AGENTS.md: ui-text-edit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Text-field semantics (L2): a buffer-agnostic TextBuffer trait (insurance against ropey 2.0 flipping char indexing to byte), a grapheme-correct caret/selection/edit model, an IME bridge over input-kit, and an a11y bridge over a11y-kit behind the `a11y` feature. Deliberately NOT an editing engine: the estate's four UI surfaces include no code editor, so a Helix-class engine would have zero consumers. ADR-0006 records the survey of five existing crates and why none was adopted. Published 2026-10-18; its composing suite found a real bug in the crate (unbounded accessible announcement) before publication.

| Registry | |
|---|---|
| area | ui |
| status | core |
| crates.io | `ui-text-edit` |
| site | <https://ui-text-edit.wyattau.com/> |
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
