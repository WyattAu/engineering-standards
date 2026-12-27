# 0053: L1 canon standards are canon-indexed, not registry-registered

- **Status**: Proposed
- **Date**: 2026-12-27
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: STANDARDS-CORE §5, STANDARDS-MODEL SM-2/SM-9,
  `STANDARDS-INDEX.md`, standards-audit 2026-12-27

## Context

The standards-audit of 2026-12-27 found the conformance-surface gap: the
dependency contract (`standards/standards.yml` in the L0 repo) registers 11
standards, while ~21 domain standards live in this repo's `docs/`
(NUMERIC, CACHELINE, ASYNC, ARENA, HUGEPAGES, PROFILING, MEASUREMENT,
DEPS, FORMAT, CONSTRAINTS, DELIVERY, API, ENDPOINTS, ABI, CI-CORE,
DECISIONS, COMMITS, REPO-HYGIENE, PROVENANCE, DEPENDENCY-COOLDOWN,
ADOPTION) and are tracked only by `STANDARDS-INDEX.md`. Registering all of
them as ids with version ranges would duplicate every canon version bump
into a second registry: maintenance without a consumer.

## Decision

1. L1 canon standards are **canon-indexed**: `STANDARDS-INDEX.md` is their
   registry of record; `standards.yml` consumers depend on the canon block
   (`ENGINEERING@^1`) plus the index rows, never on per-standard ids.
2. L1 standards carry the SM-2 header block (status, version, owner,
   tiers, oracle) and the character rule; enforcement is mechanical via
   `scripts/check-standards-index.py`, which now verifies every standard
   file cited by an index row contains a `Status:` line.
3. STANDARDS-CORE §5's per-id `depends` resolution applies to L2 standards
   and to anything that registers itself; this ADR is the recorded
   interpretation (STANDARDS-CORE §2.3 allows layer-scoped tightening with
   an ADR in the governing canon).

## Consequences

- One version bump per canon, not per standard per registry: no double bookkeeping.
- The index checker grows teeth: a standard file without a status stamp
  fails the index gate.
- The L0 repo's `standards-audit.py` surface stays what STANDARDS-CORE
  scopes it to: L0 anatomy and L2 registration.

## Alternatives

- Register all 21 standards in standards.yml. Rejected: double-maintained
  versions, zero consumers of the per-id ranges.
- Do nothing. Rejected: the audit finding is real; two shapes of standard
  with no recorded interpretation is how drift becomes policy.
