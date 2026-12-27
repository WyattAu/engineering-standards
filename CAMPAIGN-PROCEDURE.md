# CAMPAIGN-PROCEDURE: the measured development procedure for externally scored work

> **Status: PROPOSED (v0.2.0, 2026-12-26; the v0.1.0 sections stand, the amendments extend).** Source: the mmo-server-challenge
> campaign (2026-12-14 to 2026-12-26), ledger at
> `ext:arjaythedev/LEDGER.md`; the competitor evidence in
> `ext:arjaythedev/OPTIMIZATION-CATALOG.md` (460 methods, 7 layers).
> Enforcement: advisory (the first loop), per the graduation policy in
> [LOOP.md](LOOP.md). Registered in [STANDARDS-INDEX.md](STANDARDS-INDEX.md)
> as `Campaign development procedure`.

## Scope

This procedure governs any bounded, measured, externally scored development
effort: a benchmark competition, a performance target against a competitor
set, or a migration with a cutover verdict. It does not govern ordinary
feature work (OMNI-CORE) or repo scaffolding (the docs gate).

The procedure exists because one campaign ran its phases in the wrong
order and paid for it with the result: the architecture that cost 5 to 8
times per player per tick was read from the winner's public README on the
deadline week, three sessions were spent debugging a stale binary, and the
fix for the decisive failure mode landed too late to be measured by the
external gate it targeted. Every rule below names the failure it prevents.

## The phases (run in order; a phase starts only when the previous one's exit gate passes)

### P0: recon

Before the first commit of substantive work:

- CP-1: mine the top competitors' public artifacts (READMEs, submissions,
  run logs, benchmark tables) and write a one-page prior: their
  architecture, their measured per-unit costs, their known caveats.
  Oracle: the prior document exists and cites the artifact URLs.
- CP-2: record the scoreboard or baseline as a queryable data file, not
  prose (the estate.data envelope for JSON). Oracle: `scripts/benchdb.py`
  (or the campaign equivalent) parses the sources into the store.

Failure this prevents: the campaign built for ten days on a structure the
winner had already shown was 5x off; the mining that would have redirected
week one was one API call away and stayed queued.

### P1: the instrument contract

Before the first performance claim:

- CP-3: the rig state gate passes before any diagnostic: the binary under
  test is built from the head commit (hash equality), the box load is
  under the declared ceiling, and the ports the run needs are free.
  Oracle: `scripts/rig-check.sh`.
- CP-4: comparisons are interleaved (A B A B) with equal runs per arm;
  logs carry a metadata header (the arm, the date, the load, the command).
  Oracle: `scripts/abrun.sh`.
- CP-5: summaries exclude invalid runs mechanically and print the reason
  (a VOID verdict from the load generator; an incomplete run against the
  target), and report the median with the min-max range and n.
  Oracle: `scripts/abanalyze.py`.
- CP-6: external scores (labels, judge verdicts) are parsed into the
  queryable store, never read from a comment scrollback.
  Oracle: `scripts/benchdb.py`.

Failure this prevents: three sessions on a stale binary (CP-3); a
governor comparison built partly on runs the load generator itself had
declared overloaded (CP-5); a scoreboard read as memory instead of data
(CP-6).

### P2: the lanes

- CP-7: every session declares its lane (score, vote or presentation,
  breadth, infrastructure) before work starts, and the ledger records the
  lane. While the scored metric decides the ranking, the score lane holds
  a declared minimum share of sessions.
- CP-8: while an external gate is pending on a commit, the scored lane is
  frozen; the other lanes proceed. A frozen lane accepts verified fixes
  only, and never a change that would invalidate the pending gate.

Failure this prevents: the campaign's majority of sessions went to
breadth and presentation while the scored metric's lever went unexamined
(CP-7); an unmeasured-but-optimistic change would have invalidated a
pending label several times (CP-8).

### P3: the measurement contract

- CP-9: no performance claim without: the sample count, the noise floor
  of the box (measured, not assumed), and the effect size. A claim below
  the noise floor is not made.
- CP-10: the load generator is itself measured: its saturation (slow
  iterations, CPU starvation) voids a run, and the void is recorded.
- CP-11: differential tests prove equivalence where two paths must agree
  (byte-exact output on the same input), before either path ships.
- CP-12: long runs, builds, and pushes run detached with logs; session
  state lives in the ledger so a restart costs nothing.

Failure this prevents: two retracted conclusions (CP-9); a comparison
across VOID runs (CP-10); the vector-vs-scalar equivalence the winner
proved byte-for-byte and we only specified (CP-11).

### P4: the submission and the schedule

- CP-13: the harness entry points are executed cold, timed against their
  stated limits, from a pristine clone, before submission. Presence of a
  script is not verification.
- CP-14: the schedule reserves the external gate's latency: the riskiest
  unmeasured change lands early; the last verifiable change lands with a
  buffer of at least three gate latencies before the deadline.
- CP-15: the campaign's durable record (the ledger, the method catalog,
  the benchmark store) is updated in the same session as the work it
  records.

Failure this prevents: a build flow at 1721 s against a 600 s contract,
found on the deadline week (CP-13); the decisive fix landing after the
last reliable gate window (CP-14).

## The invariants (never do these, with the failure each names)

- INV-1: never interpret a diagnostic whose binary's hash was not checked
  against the source state under test. (The stale binary: 3 sessions.)
- INV-2: never state a performance conclusion from a single sample on a
  shared box. (Two retracted conclusions.)
- INV-3: never attribute box load to the code under test. (Measurements at
  load 30 to 57 retracted.)
- INV-4: never ship an entry point that has not been executed as the
  harness executes it. (The PGO build flow: 1721 s against a 600 s limit.)
- INV-5: never leave the competitor evidence unread past P0. (The winner's
  README documented the winning architecture; read on the deadline week.)
- INV-6: never kill processes by a name or pattern that matches the
  calling shell; kill by the exact executable name or PID. (Two self-kills
  in one session.)
- INV-7: never rewrite a generated script by chained substitutions; write
  it once. (Two corrupted run orders.)
- INV-8: never leave a run's validity unrecorded; the load generator's own
  verdict (VOID) is part of the data. (A comparison across invalid runs.)

## The artifacts

A campaign run under this procedure produces, at minimum:

1. The ledger: the append-only session record with the resume block
   (`estate-plan-ledger` skill shape).
2. The method catalog: the numbered methods with honest statuses
   (ADOPTED, QUEUED, SPEC, REJECTED with the reason).
3. The benchmark store: the estate.data JSON of the external scores
   (CP-6).
4. The measurement scripts: the canon copies in `scripts/` (this repo is
   the canonical home; campaign copies are vendored, not authoritative).

## The amendments (v0.2.0, 2026-12-26: the campaign's post-mortem)

The first campaign's post-mortem (the loss chain in the ledger; the
effort-allocation reconstruction: 27% score lane, 30% debugging waste,
27% vote and breadth, 13% never-shipped) surfaced the failure modes the
v0.1.0 procedure did not cover. The amendments: the lever-first
principle, the direction audit, the waste accounting. The original
sections stand unchanged; the amendments extend them.

### The lever-first principle (CP-16)

The recon prior (CP-1) must name **the dominant cost and the structural
fix** with the competitors' measured per-unit costs - not the survey of
possibility. The optimization work addresses the named levers in order.
The method enumeration (the catalog growth, the possibility survey) is
the breadth lane, not optimization work, and does not count toward the
score lane's share. The effort amplifies the direction: the wrong
direction, more effort is more waste.

### The direction audit (CP-17, INV-9)

At every phase boundary, the ledger records: the work done, the named
levers it addressed, and the alignment verdict. The work that addresses
no named lever is the breadth lane and is reclassified in the ledger.
The audit's output: the alignment share per phase; a phase below the
declared score-lane share is the procedure violation.

### The waste accounting (CP-18, INV-10)

The ledger records the waste sessions: the debugging caused by the
process failures (the stale instruments, the missing gates), the
retracted conclusions, the recovery work. The retro computes the waste
share; a campaign above 25% waste is the procedure violation and the
retro names the specific gates that would have caught it.

### The KPI declaration (CP-19)

The campaign declares the rank's metric (the score formula, the hold
thresholds, the tie-breaks) at P0, and every session's ledger entry
states its contribution to that metric. The activity (the commits, the
methods cataloged, the sessions run) is not the KPI and is reported
separately.

## Adoption

Advisory for the first loop. Graduation to gated requires: rig-check wired
into at least one campaign's pre-run step, abanalyze wired into at least
one summary, and the ledger lane declaration present in at least one
campaign session record, all cited in the index's Adoption column.
