# Estate roadmap: measurement plane + canonical algorithms

Status: proposed 2026-11-29 · Review by: 2027-02-27 (90d) · Origin: estate-wide
inventory (306 GitHub repos, 244 local clones, infra audit 2026-11-29); every
number below was measured that day, not remembered.

Two roadmap parts, one dependency: **Part 2 (algo-kit) is the first mandatory
consumer of Part 1 (measurement plane).** The estate asserts correctness
exceptionally well (canon, tiers, conformance, reproducibility) and measures
performance not at all. Part 1 builds the measurement plane; Part 2 uses it to
make one proven, measured implementation of every algorithm canonical and
retire redundant copies.

---

## Part 1: Measurement plane

Verdict: benchmarking, memory-footprint, dependency-direction, and release
plumbing are missing or unexercised estate-wide. Existing anchors: criterion
in 70 repos, iai in 17, `estate-audit.py` (drift/debt/dormant), L0–L3 layer
table, rust-kit shared CI (~120 consumers), `release-gate.py` +
`verify-reproducible.sh` (unwired outside one repo). The Makefile verb set
(`build test lint fmt fmt-check coverage contract ci`) has no `bench` verb:
benchmarking is outside the contract today.

### M-1..M-4 (P0, single sessions)

| ID | Item | Closes | First step |
|----|------|--------|------------|
| M-1 | `bench` verb + iai-callgrind leg in rust-kit | benchmarking outside contract; criterion baselines die on shared runners | add verb to invariant 2 list; iai counters are deterministic on noisy runners |
| M-2 | Dedicated bench runner | NAS runners share the box with storage workloads: timing contaminated | label workstation runner `bench`; pin cores (`taskset`) + performance governor; route tier-A bench jobs there |
| M-3 | estate-audit cron → Telegram | drift found only when someone remembers to run it | weekly cron runs `estate-audit.py`; non-empty drift/debt pages via existing Telegram alert path |
| M-4 | Forgejo CI decision (ADR) | act_runner actions layer broken (container setup); 18 half-working `.forgejo/workflows` | either fix the container layer and designate Forgejo hot-standby for tier-A repos, or demote to mirror-presence and delete the rest |

### M-5..M-10 (P1)

| ID | Item | Closes | First step |
|----|------|--------|------------|
| M-5 | dhat-rs allocation-budget kit crate | zero memory measurement estate-wide | `#[global_allocator]` + `assert_total_allocs!` helper; budgets live in `*.budget` files next to tests |
| M-6 | Binary size budgets (cargo-bloat diff in CI) | size regressions invisible; embedded C/C++ tier has budgets, Rust does not | per-crate-class caps in the same `*.budget` files |
| M-7 | Layer-direction linter | `estate-tiers.json` is data, nothing tests it: an L0 crate may depend on L2 today undetected | cargo-metadata-based check in rust-kit: L(n) must not depend on L(n+1)+ |
| M-8 | cargo-machete gate in rust-kit | unused deps accumulate silently (local config in 2 repos only) | add to the `lint` verb |
| M-9 | `cargo hack --each-feature` + `-Zminimal-versions` legs | feature-unification bugs and loose lower bounds invisible to `--all-features` | nightly allowed-fail leg first, flip to blocking per tier |
| M-10 | `release-kit` shared workflow | 1 of 306 repos ever releases; 11b/11c/11h (reproducible, provenance, SBOM) are canon-only | wire release-plz → `release-gate.py` → SBOM → attestation → GH + Forgejo release |

### M-11..M-14 (P2)

| ID | Item | Closes | First step |
|----|------|--------|------------|
| M-11 | platform-factory adoption | 0 adoptions vs 64 hand Dockerfiles: highest-leverage dogfood consolidation | point shared CI at platform-factory for image-building repos; delete hand Dockerfiles |
| M-12 | bench-hub repo + Grafana estate dashboards | no benchmark storage, comparison, or regression gate anywhere | store result JSON per (repo, bench, commit); diff vs parent with explicit measured noise floor; feed VictoriaMetrics |
| M-13 | Shared compile cache | 3 runners × 205 Rust repos rebuild cold | NAS-backed sccache or deepen GitHub cache usage |
| M-14 | Redundancy sweep in estate-audit | "0 redundancy" is asserted, never measured | quarterly report extending debt: dep-overlap scoring → merge/retire candidates |

---

## Part 2: algo-kit, canonical algorithms library

### 2.1 Verdict and goal

One repository, `algo-kit`, holding the estate's heavily optimized algorithms
and mathematics: hyperfast, low latency, low footprint, `no_std`-leaning, and
**proved**: where a better or more general solution is found, it replaces the
incumbent through a governed challenger pipeline, and every repo consumes the
canonical crate instead of re-implementing. "Best" is a recorded, measured
claim, not folklore.

Measured today (2026-11-29), the concern is scattered, not centralized:
`decimal-money`, `simd-tokenizer`, `shm-rings`, `omni-ring`, `omni-sbe`,
`shared-state` are algorithm crates spread across repos; `siphasher` and
`crossbeam-queue` are pulled directly by os-core. Each was built where it was
needed; none is measured against alternatives; redundancy is invisible.

### 2.2 Shape

- Repo `algo-kit`, os-core-style workspace (`crates/*` + xtask), one concern
  per crate, crates named `algo-{concern}` (naming-convention Rules 1–3:
  repo↔crate symmetry per member; cross-cutting brand stays `-kit` on the repo).
- Tier-A lint posture inherited from os-core: deny the panic family
  (`unwrap_used expect_used indexing_slicing panic`), deny `unsafe_code`
  except per-block justified and documented, pedantic deny, `loom`/`kani` cfg
  registered.
- Layer: crates classify L0 (pure math, `no_std`, no alloc) or L1 (allocating,
  data-structural). Hot path contract: no panics, no allocation, no syscalls;
  enforced by M-5 budgets, not vibes.
- Internal deps explicit path+version (os-core habit) so cargo-deny wildcard
  checks and crates.io publishing stay green.

### 2.3 Curriculum (seed crates, ordered by measured estate demand)

| Crate | Concern | Exists today (to absorb/retire) |
|-------|---------|--------------------------------|
| `algo-accum` | Kahan/Neumaier summation, Welford moments, EWMA, fixed-point arithmetic (penny-safe) | `decimal-money` absorbs here or stays domain-fronted over `algo-accum` |
| `algo-stream` | Streaming quantiles (P², GK, t-digest), HDR histograms, rolling windows | window logic re-implemented ad hoc across repos |
| `algo-search` | Branchless binary search, small-N sorting networks, radix sort, top-K selection | std calls with no measured alternative |
| `algo-rng` | SplitMix/PCG/xoshiro families; seeded determinism policy for benches and proptest replays | direct `siphasher` deps; no estate RNG policy |
| `algo-struct` | Ring/shm buffers (review `shm-rings` vs `omni-ring` overlap), arenas/slabs, intrusive lists, SPSC/MPSC | `omni-ring`, `shm-rings`, `shared-state` overlap |
| `algo-codec` | SBE and binary codecs | `omni-sbe` (debt: composed by no consumer suite) |
| `algo-simd` | SIMD dot products, EMA, tokenization kernels; portable-simd behind nightly feature, intrinsics fallback | `simd-tokenizer` generalizes here |

Absorption rule: an absorbed crate's repo keeps domain logic, drops the
algorithm copy, and depends on the algo-kit crate (CONSUMERS registration;
estate-audit debt clears only when a consumer suite composes it).

### 2.4 The challenger pipeline (how "better or more general" replaces)

Every algorithm carries a recorded incumbent:

1. **Spec**: one function contract + its properties in the crate's
   REQUIREMENTS.md (invariant 9 shape).
2. **Oracle**: a naive reference implementation ships as a test-only module,
   forever: differential + property testing compares optimized vs oracle on
   every commit, not just at adoption.
3. **Proof ladder** (invariant 11f): proptest campaigns (seeded, replayable)
   → kani for bounds/index/overflow on L0 crates → Lean for core theorems
   (docs/lean-pkg.md governs packaging; clawdius proof pattern is the local
   precedent). CI prints `#print axioms`; any `sorry` fails the build.
4. **Measure** (Part 1 plane): iai-callgrind counters for determinism,
   criterion on the `bench` runner for wall-clock, dhat allocation budget,
   binary size budget. A challenger wins only by a margin above the measured
   noise floor, recorded in the result JSON.
5. **Adopt**: semver-checks green; general-over-fast swaps (e.g., a const-generic
   version replacing two monomorphized copies) count as wins too, not just
   speed. Estate-integration suite migrates consumers; DECISIONS entry records
   incumbent, challenger, delta, date.
6. **Retire**: the superseded implementation is deleted, never kept behind a
   feature flag; the oracle module is the only survivor.

### 2.5 Phases

| Phase | Scope | Acceptance |
|-------|-------|------------|
| A0 | Estate survey: grep all repos for re-implemented algorithms (search/sort/hash/rng/accumulators/windows); produce the absorb/retire matrix | matrix lands in this repo as `docs/algo-survey.md`; every row has file:line evidence |
| A1 | Seed workspace with 3 crates from the survey's top-redundancy rows (likely `algo-accum`, `algo-search`, `algo-rng`) | each: oracle + proptest + iai budgets green in rust-kit CI; tier-A lint posture |
| A2 | Migration sweep: consumers switch, absorbed crates shrink, CONSUMERS registered | estate-audit debt for absorbed crates reports zero; M-7 linter passes on algo-kit's own dep graph |
| A3 | Proof deepening: kani on all L0 crates; Lean theorems for the 5 most load-bearing properties (e.g., penny-safety of fixed-point ops, monotonicity of quantile estimators) | `#print axioms` clean, no `sorry`, proofs listed in each crate's REQUIREMENTS.md |

### 2.6 Interlocks

- algo-kit is the first repo where M-1 (`bench` verb), M-2 (bench runner),
  M-5/M-6 (alloc + size budgets) are mandatory, not optional: it validates
  the measurement plane before estate-wide rollout.
- A0 survey feeds M-14 (redundancy sweep): same scoring function.
- `algo-codec` adoption is the intended cure for the omni-sbe debt finding
  (published, composed by nobody).
- Naming: any rename decision goes through docs/naming-convention.md, not this
  roadmap.
