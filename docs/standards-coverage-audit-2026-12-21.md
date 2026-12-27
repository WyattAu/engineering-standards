# Standards coverage audit: the 20-domain standardization request

> Informative note (2026-12-21). Not a standard: it maps a requested domain
> list onto `STANDARDS-INDEX.md` and records the gaps. Method: read the seven
> standards-dist projections, `STANDARDS-MODEL.md`, `STANDARDS-INDEX.md`,
> `docs/data-envelope.md`, and the estate-registries ontology.

## Verdict

The estate already has the machine: one meta-standard
(`STANDARDS-MODEL.md`, SM-1..SM-11), one published coverage index
(`STANDARDS-INDEX.md`: 68 concerns, 60 with a standard, 50 with a machine
check, 31 gated, 7 with no standard), and one extraction policy
(`estate-registries` EP-1..EP-8). Of the 20 requested domains, 9 are
covered, 6 are partial, and 5 are real gaps. The gaps cluster in artifact
formats, storage placement, delivery process, and the repo constraints
manifest; none needs a new meta-standard.

## The 20 requested domains

| Requested | Verdict | Address today | Enforcement |
|---|---|---|---|
| Coding style | covered | OMNI-CORE 1..12; `docs/naming-convention.md`, `docs/layers.md`, `docs/DEPS-STANDARD.md`, `docs/NUMERIC-STANDARD.md`; PATTERN-CORE | gated + advisory |
| Prompt style | covered | CONTEXT-CORE CX-1..CX-14; AGENTSPEAK; PRESENT | review + voice-lint |
| Documentation | covered | SPEC-CORE; DOC-STYLE; PRESENT; `DECISIONS.md` DC-1..DC-8 | gated |
| Best practices | covered | PATTERN-CORE (176 constructs, 12 refusals, 25 baseline, 31-node graph) | router + review |
| Data representation | partial | `docs/data-envelope.md` rules 1..7 (persistence); `docs/NUMERIC-STANDARD.md` NS-1..NS-27 (numbers) | declared + exemplars |
| Data storage | partial | `inv-target-hygiene` (estate-registries EP-4), `docs/data-envelope.md` rule 7, and FORMAT §Placement; still no index row of its own | review |
| Color schemes | covered | `DESIGN.md` DS-1..DS-19; `scripts/check-design-tokens.py` | gated |
| Data formats | partial | estate.data envelope for durable state only; no interchange policy | review |
| File formats | gap | No concern row | none |
| File type choice | gap | No concern row | none |
| Roadmap styles | gap | `ROADMAP.md` appears only as a truth-table example in SPEC-CORE §3 | none |
| ADR styles | covered | `DECISIONS.md` DC-1..DC-8; `scripts/check-adr.py`; `estate-registries/adr/` | gated |
| Development ordering | partial | Process skills (blueprint, plan-ledger, orch-pipeline, rigor loop); no canon address | none |
| Development cycle | partial | Same skill set; no single default cycle | none |
| Constraints file | gap | Closest: AGENTS.md contract (OMNI-CORE 11i) and the truth table (SPEC-CORE §3) | none |
| Constraint specification | partial | SM-2..SM-5 govern how a standard states constraints; no repo-level manifest | review |
| Mathematics used | covered | `docs/NUMERIC-STANDARD.md` NS-1..NS-27; PATTERN P11/P12; `docs/MEASUREMENT-STANDARD.md` MS-1..MS-14; OMNI-CORE 11f | declared + exemplars |
| Crate boundaries | covered | `docs/naming-convention.md`; `docs/layers.md`; EP-3 extraction heuristics; kit catalog; io-lanes | gated |
| Modularization definition | partial | `docs/layers.md` + OMNI-CORE 3 (monorepo-first) + module-governance skill; no ladder definition | advisory |
| Dictionary | covered | `estate-registries/ontology/terms.json` + EP-6 (one term, one home) | build gate |

Tally: 9 covered, 7 partial, 4 gaps.

## Gap register

| Concern | Proposed id | Proposal | Target evidence class |
|---|---|---|---|
| File and data format selection | FORMAT `FM-1..` | `docs/FORMAT-STANDARD.md`: durable state -> estate.data JSON; docs -> Markdown; specs -> SPEC.md; config -> TOML; interchange -> JSON; tabular export -> CSV/Parquet; logs -> line JSON or text; YAML only where a tool demands it | GATE (walker + review) |
| Storage placement | STORAGE `ST-1..` | Folded into `docs/FORMAT-STANDARD.md` §Placement: the invariant is `inv-target-hygiene`; do not mint a second address | REVIEW |
| Repo constraints manifest | CONSTRAINTS `CN-1..` | `CONSTRAINTS.md` per repo: adopted canons with pins, local invariants, forbidden operations, each line machine-checkable | GATE (pin check) |
| Delivery cycle | DELIVERY `DL-1..` | `docs/DELIVERY-STANDARD.md`: default cycle (intent -> plan -> failing test -> implement -> verify -> review -> gated commit) and when orch-*, blueprint, and plan-ledger apply | REVIEW |
| Roadmap document | SC-12 (proposed) | A section in SPEC-CORE, not a new canon: roadmap = milestones + plan-ledger pointer, status-stamped | REVIEW |

## Partial concerns: extend, do not mint

- **Data representation**: `docs/data-envelope.md` covers persistence. Add field rules (identity strings with kind prefixes, RFC3339 UTC time, units in field names, no float money) citing PATTERN P11/P12 and NS ids.
- **Modularization**: define the ladder (module -> package -> crate -> repo) in `docs/layers.md`; the knowledge exists, the single address does not.
- **Constraint specification**: keep SM-2..SM-5 as the authoring rules; `CONSTRAINTS.md` is the adoption manifest they lack.
- **Development ordering and cycle**: one DELIVERY standard replaces the overlap, it does not add a seventh process skill.
- **Data formats and file types**: both resolve through FORMAT; do not write three documents.

## Findings outside the request

> Corrected 2026-12-27: finding 2 overstated the omissions. AGENTSPEAK and
> PRESENT live in `WyattAu/standards` (`standards/AGENTSPEAK.md`,
> `standards/PRESENT.md`) and were already covered by the map's
> "standards (L0)" row; the estate-registries row was added 2026-12-21
> (context-standards `30a261a`). What remained was the DS collision
> (resolved by ADR-0047) and the estate-registries projection follow-up.

1. **`DS` is overloaded**: `DESIGN.md` uses DS-1..DS-19 and `docs/DEPS-STANDARD.md` uses DS-1..DS-6. One namespace per id family, or citations become ambiguous.
2. **CONTEXT-CORE §4 disagrees with distribution**: the map lists `seo-standards` (not projected by standards-dist) and omits AGENTSPEAK, PRESENT, and estate-registries (all projected). The map and the packaging disagree in both directions.
3. **estate-registries has no standards-dist projection yet** (its README records the follow-up). Its ontology is the dictionary the request asks for, so it belongs in the map even before the pin exists.
4. **The request's items map to layers, not one document**: code, data, docs, process, semantics, presentation. A single "standardize everything" document would violate SM-1 by restating six canons.

## Recommended order

1. Append the five gap rows to `STANDARDS-INDEX.md` with Standard `none` and Enforcement `none` (the index's own protocol), then write each document and flip the row. The gate fails on dangling citations, so row and document land in the same PR.
2. FORMAT first: it closes data formats, file formats, and file type choice at once.
3. CONSTRAINTS second: it is the adoption mechanism every other standard needs.
4. DELIVERY third: process, gated by review only.
5. Extend `docs/data-envelope.md` and `docs/layers.md`; mint no new canons for them.
6. Fix CONTEXT-CORE §4 and the `DS` collision in the same pass, each with its ADR where the repo requires one.
