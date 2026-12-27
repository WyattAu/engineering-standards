# Optimization procedure (OP-1..OP-8)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: MEASUREMENT-STANDARD (MS-1..14, 268 Rust
> repos) and PROFILING-STANDARD (PF-1..18, 0 stored profiles) exist; this
> procedure binds them into the loop an optimization actually follows.
> Estate law it operationalizes: "Evaluated and rejected is a first-class
> outcome" (AGENTS rule 1).

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: procedure contract; the benches and oracles it routes to are the executable halves.` |

## The loop

| Stage | Output | Owner |
|---|---|---|
| baseline | committed bench numbers (criterion or iai) before any edit | MS-3..MS-6 |
| profile | stored profile naming the hotspot (PF-1..18) | OP-2 |
| hypothesis | one sentence: what gets faster and by how much | OP-3 |
| change | the optimization, smallest first | |
| equivalence | optimized kernel matches the reference on golden vectors | SC-6, OP-4 |
| verdict | landed with budgets updated, or rejected with evidence | MS-9..MS-12 |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| OP-1 | No optimization starts without a committed baseline in the repo it lands in. | MEASURE | a number after the fact is marketing (DOC-STYLE §2) |
| OP-2 | The profile is stored and named (PF); "it seems slow" is not a hypothesis. | TEST | the profile survives for the next person |
| OP-3 | The hypothesis states the predicted delta before the change; landing without hitting it is a rejection, not a fudge. | REVIEW | pre-registration is what keeps the loop honest |
| OP-4 | An optimized kernel proves equivalence to the reference on golden vectors (SC-6 oracle rule); a faster wrong answer is a defect. | TEST | speedups are the classic place correctness dies |
| OP-5 | Landing updates the budgets it consumes: allocation budgets, percentile budgets, size caps (MS-7..MS-12). | MEASURE | budgets that lag become fiction |
| OP-6 | Rejected optimizations are recorded with their measured numbers; the record of not doing it is as valuable as the change. | MEASURE | the estate paid for that knowledge; keep it |
| OP-7 | Memory work states its shape: allocation count/capacity budget (MS), an arena class (AR-1..21) where lifetimes allow, peak-RSS for services. | MEASURE | memory wins are budgets, not vibes |
| OP-8 | Compile-time is also a budget: a change that grows clean-build time materially (cargo timings, MEASURE) needs its own justification. | MEASURE | iteration speed is a production resource |

## Adopting

The index row lands at `declared`; OP-1..OP-4 gate by review immediately
(they are DL-12 review criteria for any perf-flavored PR), and the stored
profile (OP-2) flips to gated when bench-hub's profile store lands.
