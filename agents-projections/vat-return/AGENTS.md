# AGENTS.md — vat-return

<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->
Generated 2026-12-09 from engineering-standards/estate.yml.

**What this is**: VAT return boxes computed from the documents: AR invoices via invoice-kit, AP bills via ap-kit, vocabulary from vat-rules. Only deductible input tax reaches Box 4 — the crate takes bills, not numbers, so it cannot be handed a raw tax total by mistake; the non-deductible part's net still counts in Box 7. Currencies are refused rather than converted; a document outside the period is a loud error. Domestic reverse-charge filing rules out of scope and documented. Published 2026-10-07.

| Registry | |
|---|---|
| area | money |
| status | core |
| crates.io | `vat-return` |
| site | https://vat-return.wyattau.com/ |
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
