# AGENTS.md — docs-core

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: Rust docs pipeline core (L2): CommonMark+GFM to HTML with astro-island-compatible island emission and the JS shim — the seam that lets a Rust shell hydrate the estate's existing SolidJS islands (Leptos/Dioxus islands are Rust/WASM-only). Consolidates Tachyon, docs-pipeline and the starlight-* stack (ADR-0004 §2.5). Added 2026-10-18.

| Registry | |
|---|---|
| area | docs |
| status | support |
| crates.io | `docs-core` |
| site | https://docs-core.wyattau.com/ |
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
