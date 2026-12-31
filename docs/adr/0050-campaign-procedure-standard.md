# ADR-0050: adopt the campaign development procedure as an estate standard

- **Date**: 2026-12-25

## Status

PROPOSED (2026-12-25)

## Context

The mmo-server-challenge campaign (2026-12-14 to 2026-12-26) produced a
submission that scored 9,000 players against competitors at 21,000 to
28,000, and the gap decomposed into causes that are process, not talent:

1. The competitor evidence (the winning architecture, measured per-unit
   costs, published methodology) was public and unread until the deadline
   week. The campaign optimized a fanout structure the winners had
   already replaced with one 5 to 8 times cheaper per player per tick
   (6 ms vs 26 ms tick p95 at 10,000 players, same box class).
2. Three sessions were spent debugging a rig whose binary predated the
   fix under test; the freshness check existed and was not run.
3. Performance conclusions were stated from single samples on a shared
   box (load 30 to 57) and had to be retracted when interleaved runs and
   VOID-exclusion analysis showed the claims rested on invalid runs.
4. The submission's own build flow took 1721 s against the harness's
   600 s limit; the entry points had never been executed as the harness
   executes them despite passing a presence-based audit.
5. The fix for the decisive failure mode (the join-burst admission) was
   diagnosed and landed in the final days, and its first external
   measurement was consumed by an infrastructure failure.

The campaign did produce working measurement tooling in its final days:
an interleaved A/B runner, an analyzer that excludes invalid runs with
printed reasons, an external-score database, and a rig freshness gate.

## Decision

Adopt `CAMPAIGN-PROCEDURE.md` as an estate standard (advisory, one loop):
five phases (recon, instruments, lanes, measurement, submission), fifteen
requirements (CP-1..CP-15), eight invariants (INV-1..INV-8), with four
canonical gate scripts in `scripts/`:

- `rig-check.sh`: the environment freshness gate (binary hash and source
  mtime, load ceiling, port ownership) before any diagnostic run.
- `abrun.sh`: the interleaved comparison runner with per-run metadata.
- `abanalyze.py`: the summary with mechanical VOID and incomplete-run
  exclusion and the median, range, and n per arm.
- `benchdb.py`: the external-label database parser (estate.data store).

## Consequences

- The next measured campaign starts with competitor recon (P0) before
  the first commit; the prior document is an artifact the plan must cite.
- Measurement tooling is canon-owned: campaign copies are vendored, the
  estate copies evolve.
- The procedure is advisory for one loop; graduation to gated requires
  the adoption evidence named in the standard's Adoption section.
- The index gains one row; the totals move from 71 concerns / 63 with a
  standard to 72 / 64, advisory 16 to 17.

## Evidence

- The campaign ledger: `ext:arjaythedev/LEDGER.md` (the loss chain,
  the stale-binary incident, the retracted conclusions, the entry-point
  audit).
- The method catalog: `ext:arjaythedev/OPTIMIZATION-CATALOG.md` (460
  methods; the competitor-mining item that stayed queued).
- The competitor label tables: the mmo-server-challenge PRs 14, 18, 20,
  22, 23, 28.
