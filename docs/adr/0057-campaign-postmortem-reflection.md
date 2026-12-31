# ADR-0057: reflect the campaign post-mortem into the development procedure and the pitfalls

- **Date**: 2026-12-26

## Status

ACCEPTED (2026-12-26)

## Context

The mmo-server-challenge campaign (ADR-0050's source) lost by 3x despite
roughly 30 sessions of effort. The effort-allocation reconstruction
(the ledger) attributes the sessions: 27% score lane, 30% debugging and
measurement waste, 27% vote and breadth lanes, 13% never-shipped
experiment, 10% the v2 architecture. The loss chain's root: no recon
phase (the winning architecture was public in the competitors' READMEs
and unread until the deadline week); the effort amplified the wrong
direction. The v0.1.0 procedure (ADR-0050) covered the instruments and
the schedule but not the allocation, the lever identification, or the
waste accounting.

The failure modes hit for real and not yet in PITFALLS.md:
- the conclusions running ahead of the instruments (two retracted
  verdicts; the stale-binary incident inc-diagnostic-stale-binary)
- the shell harness backgrounding its own variable assignments (the
  trailing `&` on an `&&` chain: the execs ran with empty variables)
- the activity-rank inversion: 460 methods cataloged while the one
  structural lever (the ownership model, 4x per-player cost) went
  unexamined

## Decision

1. Amend CAMPAIGN-PROCEDURE.md to v0.2.0: the amendments add
   - the lever-first principle (CP-16): the prior names the dominant
     cost and the structural fix; the enumeration of possibility does
     not count as optimization work
   - the direction audit (CP-17, INV-9): the phase-boundary alignment
     audit of the work vs the named levers
   - the waste accounting (CP-18, INV-10): the ledger records the waste
     sessions; above 25% is the procedure violation
   - the KPI declaration (CP-19): the rank's metric declared at P0;
     every session states its contribution
2. Record the five failure modes in PITFALLS.md (the instrument-first,
   the recon, the shell backgrounding, the flap recovery, the
   activity-rank inversion).
3. Keep the enforcement advisory for the first loop (the graduation
   policy in LOOP.md).

## Consequences

- The next campaign's plan is checked against the prior's named levers;
  the optimization work that addresses no named lever is the breadth
  lane and is visible as such in the ledger.
- The retro's waste share is a procedure metric: above 25% names the
  specific gates that would have caught it.
- The pitfalls are reusable beyond campaigns: the shell backgrounding
  and the instrument-first rules apply to any measured work.

## Evidence

- The ledger: `ext:arjaythedev/LEDGER.md` (the allocation
  reconstruction, the loss chain)
- The post-mortem: `ext:arjaythedev/POSTMORTEM.md`
- The competitor label tables: the mmo-server-challenge PRs 14, 18, 20,
  22, 23, 28
