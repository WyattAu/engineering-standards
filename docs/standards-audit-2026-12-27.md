# Standards audit (2026-12-27)

> Informative audit of the standards corpus, meta-layer first. Evidence:
> full reads of STANDARDS-CORE, STANDARDS-MODEL, SPEC-CORE, CONTEXT-CORE,
> OMNI-CORE, EP-1..8; index and registry measurements dated below.

## Verdict

The corpus is strong on anatomy and weak on adoption and self-proof. One
urgent robustness item existed (the 2027-01-01 gate flips) and is resolved
as of this audit; the largest structural finding (the conformance-surface
gap) is resolved by ADR-0053; sprawl now has a gate (SM-14, ADR-0054).

## Meta-layer findings and dispositions

| Finding | Disposition |
|---|---|
| Conformance surface gap: standards.yml registers 11 of ~30 standards; the L1 docs standards were outside the dependency contract | ADR-0053: L1 standards are canon-indexed (STANDARDS-INDEX is their registry); header stamps enforced by `check-standards-index.py`; 7 files stamped (OMNI-CORE, AGENTS, REPRODUCIBILITY, MUTATION, naming-convention, layers, feature-compatibility) |
| Sprawl: index grew 68 to 77 in six weeks; nothing required evidence to draft; nothing retired zero-adoption standards | SM-14 + ADR-0054: evidence before drafting; quarterly zero-adoption retirement sweep; first sweep listed below |
| 2027-01-01 flips (SC-4 REQ cross-check at tier S; SC-10 llms freshness at S,K) unmeasured | Measured 2026-12-27: 182 tier S/K repos with docs blocks, 22 with llms.txt, 12 stale. All 12 fixed same day: engineering-standards got its first truth table (SC-1) + `scripts/gen-llms.py`; fresco, fetch-kit regenerated; 9 repos given truth tables + regenerated llms.txt (accounting-spec 0058904, docs-core 2513f72, accessctl f170b45, breaker 06c726b, cachekit 4c3cb37, ratelimit ca08f3e, retry-backoff 1ff93c3, uring-kit b58c64b, validkit a64a046, plus fix commits). `gen-llms.py` is the estate generator; regeneration is mechanical now |
| SM-4 MEASURE class has no collector | queued: adoption collector script (SM-10 automation) |
| CX-1 usage evidence unmeasured; standards-map hand-maintained | queued: telemetry + map generation (metaprogramming backlog) |
| OMNI-CORE adoption tail: 11c 6/125, 11h 1/125, 11g 0/125, 11j 0/125 | queued: declare template-only vs estate-mandated per row in the index |
| standards-dist pins stale after this week's canon changes | resolved: projections rebuilt from spec 208147a, eng 1dcebaf, standards 2cd78a2, context a31c1e5, registries a374560; `build.sh --check` exit 0; pushed 2a8f22c |
| Gate self-proof: 4 gate libraries seeded (50 cases), engineering-standards gates unseeded | partially resolved: check-standards-index (7 cases) and release-gate pure functions (5 cases) seeded; estate-audit and check-layers need network/cargo fixtures, queued |

## Zero-adoption sweep (SM-14, first run 2026-12-27)

- `none` rows now drafted: fuzzing (FZ), update operations (UO), incident
  response (IR), all grounded and registered in this audit.
- Declared, 0 adoption, owed a pilot or tombstone at the next sweep:
  ASYNC, ARENA, HUGEPAGES, PROFILING.
- Exempt until the 2027-06 sweep (younger than two sweeps): FORMAT,
  CONSTRAINTS, DELIVERY, API, ENDPOINTS, ABI.
- Remaining true gaps (kept as named gaps): performance budgets as gates,
  visual regression, privacy/data retention.

## Domain dispositions

| Group | Action |
|---|---|
| NS, CL | gate the 3 exemplars; execute the cache-line triage plan, then delta gate |
| AS, AR, HP, PF | pilot in executor-kit/shm-rings this quarter or tombstone |
| FORMAT, CN, DL, AP, EN, AB | first adopter landed: engineering-standards CONSTRAINTS.md (CN pilot); next: endpoint probe in one service, one golden FFI header in pgrust |
| COMMITS, PV, lean-pkg | fix campaigns or documented acceptance at the quarterly review |
| ADR-0050 campaign procedure | ratify or retire at the same review |

## First adopter

`CONSTRAINTS.md` (this repo) is the first CN adopter: adopted canon pins,
invariants with runnable checks, forbidden operations. Its shape is the
template other repos copy.
