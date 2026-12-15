# AGENTS.md: rt-kit

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-15 from engineering-standards/estate.yml.

**What this is**: Runtime introspection plane (ADR-0027, ADR-0028): rt-counters (L0: typed monotonic counter readings per catalog P-6/P-7/P-8/P-9/P-10/P-11/P-12/P-13/P-16/P-27, deltas with documented wrap/restart integrity L-9, zero-denominator-safe rates L-1, shard delta and snapshot merge L-2, sample counts L-4) with the ADR-0028 law harness. IO lane wasm (pure logic); procfs readers land in rt-proc (native-only). Kit-freeze discipline: one crate fully done before the next. Created 2026-12-14.

| Registry | |
|---|---|
| area | infra |
| status | support |
| crates.io | `rt-counters` |
| site | <https://rt-kit.wyattau.com/> |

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
