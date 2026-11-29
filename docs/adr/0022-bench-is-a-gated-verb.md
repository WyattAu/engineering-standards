# 0022: Bench is a gated verb

- **Status**: Accepted
- **Date**: 2026-11-29
- **Deciders**: Wyatt Au
- **Relates to**: OMNI-CORE.md invariant 2 (verb set), invariant 7 (allowed-fail leg), docs/ROADMAP.md (M-1, M-2, M-5, M-6, M-12), rust-kit.yml `bench` job

## Context

The estate measured zero benchmark storage, comparison, or gating: criterion
baselines live per-clone and die on shared runners; `bench-regression` in
rust-kit runs criterion with `--save-baseline ci || true` (visibility, never a
gate); the Makefile verb set had no `bench` verb, so benchmarking sat outside
the contract. Wall-clock criterion is unusable as a gate on shared runners
(neighbor load moves numbers by double-digit percent); instruction-count
benchmarking (iai-callgrind, valgrind counters) is deterministic on any runner.

## Decision

1. `bench` joins the verb set (invariant 2): `build test bench lint fmt
   fmt-check coverage contract ci`. Every kit repo may expose `make bench`;
   repos without benches make it a no-op that says so.
2. rust-kit gains an `iai` input: tier-A repos gate on iai-callgrind
   instruction/memory-access counters; a counter regression fails the job.
   Criterion stays available (`bench-regression` input) for wall-clock
   visibility, never as a gate.
3. Wall-clock comparison (bench-hub, M-12) runs only on a dedicated runner
   (`bench` label) with pinned cores and performance governor; NAS runners
   are disqualified for bench jobs (storage contention).
4. Allocation and binary-size budgets (`*.budget` files, checked by the
   rust-kit bench job) land with the alloc-kit crate (roadmap M-5/M-6); this
   ADR reserves the file name and gate position so budgets arrive as a
   contract, not a convention.

## Consequences

- Tier-A repos flip their bench job from visibility to gating as they add
  iai benches; the flip is per-repo, recorded in ADOPTION.md.
- `cargo install --locked iai-callgrind-runner` runs in the shared job, so
  consumers add only the dev-dependency and bench file.
- No verdict on noise floors here: bench-hub (M-12) measures and records
  them; until then, iai counters are the only admitted gate signal.
