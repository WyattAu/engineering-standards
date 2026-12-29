# ROADMAP: standards estate, 2027 Q1-Q2

> **Status: CURRENT (2026-12-27).** Projection per SPEC-CORE §12 (SC-12):
> every item points at its source; a source that dies deletes the item.
> Sources: `docs/standards-audit-2026-12-27.md`, `docs/estate-sweep-2026-12-27.md`,
> `docs/ci-cost-audit-2026-12-22.md`, the SM-12 issue queue
> (estate-registries#1, #2, SimpleInfrastructureStack#263, #264), and the
> session ledger `/tmp/opencode/estate-standardization/LEDGER.md`.

## January (30 days)

| Id | Item | Status | Target | Owner | Source |
|---|---|---|---|---|---|
| R1 | April-1 llms.txt campaign, batched truth-table + gen-llms sweeps | FROZEN (2026-12-29: 175/182 tier-S/K repos carry truth table + llms.txt on default branch, fetch-fresh measured; 2 PRs armed, 4 exceptions recorded) | 2027-04-01 | standards sessions, batched | estate.yml docs blocks; sweep doc § readiness; ledger campaign rows |
| R2 | Graduate AP-3: semver-checks advisory to gated | DRAFT | 2027-01-27 | engineering-standards | API-STANDARD AP-3; release-gate 2a63c2d |
| R3 | estate-strategies scaffold, port, publish | DRAFT | 2027-01-31 | engineering-standards | sweep doc §third pass (EP-3 fired, name reserved) |
| R4 | #263 completion: sys-check asserts repo-lease presence | DRAFT | 2027-01-15 | dotfiles owner | SimpleInfrastructureStack#263; dotfiles 5315b0c |
| R5 | Incident #1 conversion: invariant-class decision (ADR) | DRAFT | 2027-01-15 | estate-registries owner | estate-registries#1 |
| R6 | Ratify the ADR backlog (0046, 0047, 0051-0054, spec-0006, 0050) | DRAFT | 2027-01-31 | Wyatt Au | docs/adr/ Proposed set |
| R7 | First adopters: CONSTRAINTS.md in one kit; endpoint probe in one service; first stored profile (OP-2) | DRAFT | 2027-01-31 | kit/service owners | FORMAT/CN/EN/OP index rows |

## Q1 (through April 1)

| Id | Item | Status | Target | Owner | Source |
|---|---|---|---|---|---|
| R8 | April-1 flip lands clean: truth table + llms presence at k,d, re-measured | DRAFT | 2027-04-01 | standards sessions | R1; spec-audit recorded commands |
| R9 | AS/AR/HP/PF pilots in executor-kit, shm-rings: adopt or tombstone | DRAFT | 2027-03-31 | kit owners | STANDARDS-INDEX declared rows; SM-14 |
| R10 | Cache-line delta gate after hot-spot triage (shm-rings 10, executor-kit 7) | DRAFT | 2027-03-15 | kit owners | docs/cacheline-triage-2026-12-27.md |
| R11 | ABI golden headers: pgrust, Tachyon; check-abi follows | DRAFT | 2027-03-31 | FFI crate owners | docs/ABI-STANDARD.md AB-6 |
| R12 | Fuzz wave 1: parser crates in the deep lane | DRAFT | 2027-03-31 | kit owners | docs/FUZZ-STANDARD.md FZ-1..3 |
| R13 | SV-5 CVE registry lands with first tracked advisory | DRAFT | when triggered | estate-registries | SECURITY-STANDARD SV-5; #2 pattern |
| R14 | Ownership audit: CODEOWNERS beyond 10/417, unowned modules listed | DRAFT | 2027-03-31 | Wyatt Au | constitution thin spot 6; batch-2 items 59/88 |
| R15 | Adoption collector: SM-10 numbers generated, not hand-run | DRAFT | 2027-03-15 | engineering-standards | STANDARDS-MODEL SM-10 |

## Q2 (through June)

| Id | Item | Status | Target | Owner | Source |
|---|---|---|---|---|---|
| R16 | June sweep judges FORMAT/CN/DL/AP/EN/AB: adopted or tombstoned | DRAFT | 2027-06-30 | standards audit | SM-14 exemption expiry |
| R17 | Canon DSL decision (191 has 3 consumers? two sweeps?) | DRAFT | 2027-06-30 | engineering-standards | estate-registries#2 landed; EP-3 |
| R18 | Gate composition decision (193) if duplication measured | DRAFT | 2027-06-30 | engineering-standards | sweep doc: measurement inconclusive |
| R19 | Performance budgets as gates when bench-hub stores profiles | DRAFT | 2027-06-30 | MS + bench-hub owners | index `none` row |
| R20 | Runner SLO + capacity forecast live | DRAFT | 2027-04-30 | fleet owner | SimpleInfrastructureStack#264 |
| R21 | Merge queue adoption begins (11g) | DRAFT | 2027-06-30 | kit repos | OMNI-CORE 11g; index 0/125 |
| R22 | State-of-the-estate report: totals, adoption, thin spots | DRAFT | 2027-06-30 | standards audit | CONSTITUTION thin spots; index totals |

## Standing cadences (wired, not roadmap items)

Hourly sys-check + `build.sh --check`; weekly concept-lint + UO-6 count +
capability sweep; monthly measurement sweep (recorded commands);
quarterly SM-14 zero-adoption sweep + standards audit + exception
expiries; continuous SM-12 flaw queue.

## Risks

1. R1 is the only cliff that can hurt: ~160 repos, high concurrent-session
   volume; January batching converts cliff to routine.
2. Eleven Proposed ADRs mean unratified law; R6 removes the ambiguity.
3. Declined-by-canon items (192, 193) stay declined until their recorded
   triggers fire; cleverness is not evidence (SM-14, EP-3).
4. This roadmap is a projection: when a source dies, the item is deleted,
   not annotated (SC-12.3).
