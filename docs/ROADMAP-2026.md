Status: ARCHIVED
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
| `algo-struct` | moved to ds-kit (Part 3): structures, not algorithms | `omni-ring`, `shm-rings`, `shared-state` overlap |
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
| A3 | Proof deepening: kani on all L0 crates; Lean theorems for the 5 most load-bearing properties (e.g., penny-safety of fixed-point ops, monotonicity of quantile estimators) | `#print axioms` clean, no `sorry`, proofs listed in each crate's REQUIREMENTS.md. DONE for the Lean half on math-kit (math-kit-proofs v0.1.0, d3dbc5d, Proofs CI green; 10/13 theorems axiom-free) and for the kani half estate-wide (2026-12-03/04, kani 0.67.0, REQUIREMENTS.md ladders in every crate): 18/18 L0 product crates verified - type-fixed 26d2c06 (penny-safety: totality/exactness/units/order, full i128), algo-kit 69c53fa d990b8b a026ff5 f43e972 (search-vs-oracle, RNG bit-identity, rank-vs-oracle + q-monotonicity, compensated exactness + Welford), ds-kit 92b3a5c 871b325 ec8bcb4 (ring capacity, arena budget 2768 checks, mpmc pure subset - Vyukov protocol stays with loom), alloc-kit 50f1ab2 (accounting + budget, full usize), enc-kit 55d0e62 0c36ec4 (wire round-trips, hostile-buffer totality), math-kit 40ad0f1 0947377 (concrete-instance laws; abstract laws at property+Lean tiers; CSR invariants), pipe-kit 424007c 4630337 (handoff differential; async pure subset - waker protocol stays with loom), hash-kit b0fb175 36e4208 (streaming-split equivalence exhaustive, boundary determinism/window purity), num-kit ec85ef8 (documented residual bound proven exhaustively on the symbolic 2x2 diagonally-dominant family, 3353 checks). Zero real contract violations; every counterexample was a harness bug, fixed and re-verified. Honest limits recorded per crate (CBMC symex walls, statistical claims, and concurrency claims stay at property/measurement/loom tiers). Residual: kani CI jobs exist only in enc-kit so far; adding the kani action to the other kit CI files is follow-up |

### 2.6 Interlocks

- algo-kit is the first repo where M-1 (`bench` verb), M-2 (bench runner),
  M-5/M-6 (alloc + size budgets) are mandatory, not optional: it validates
  the measurement plane before estate-wide rollout.
- A0 survey feeds M-14 (redundancy sweep): same scoring function.
- `algo-codec` adoption is the intended cure for the omni-sbe debt finding
  (published, composed by nobody).
- Naming: any rename decision goes through docs/naming-convention.md, not this
  roadmap.

---

## Part 3: type-kit and ds-kit, the data type and structure kits (added 2026-11-29)

Same contract as Part 2: L0/L1 leaf crates, tier-A lint posture, hot path
with no panics/allocation/syscalls, oracle-forever differential testing,
proof ladder, iai-gated benches, absorption through CONSUMERS registration.
They exist because the survey (docs/algo-survey.md) measured the same
duplication engine in structures and types that Part 2 measured in algorithms.

### 3.1 `type-kit`: primitive types with proofs

| Crate | Concern | Absorbs (survey evidence) |
|-------|---------|--------------------------|
| `type-fixed` | Fixed-point decimals, bounded ints, penny-safe arithmetic (rounding policy explicit) | invoice-kit/src/lib.rs:167 Decimal; clawdius cents x3 (byte-identical billing files); `money` stays the domain front, `type-fixed` the primitive |
| `type-ordered` | Total-ordered floats (NaN-free ordering), comparable wrappers, checked-float wrappers | sort-heavy quant code re-implementing comparators |
| `type-nonempty` | Non-empty slices/maps/strings, BoundedU<N> newtypes | bounds-checked re-validation scattered across crates |

Proof ladder emphasis: total-order properties (trichotomy, transitivity) and
penny-safety (multiplication/rounding invariants) are the first Lean targets;
they are machine-checkable and load-bearing (A3 extends to these repos).

### 3.2 `ds-kit`: data structures, memory-budgeted

| Crate | Concern | Absorbs |
|-------|---------|---------|
| `ds-ring` | Fixed-capacity sample/latency rings, SPSC over shared memory | clock-kit LatencyRing, omni-tick segments, vane/crates/vane-kernel/src/spsc.rs:19, percentile-kit tracker (4x eviction-cursor machinery); shm-rings keeps only the cross-process layout |
| `ds-heap` | d-ary heaps, indexed priority queues (decrease-key: order-book shape), double-ended queues | top-K selection re-implementations |
| `ds-bitset` | Compressed bitsets, bit-packed arrays | ad-hoc u64 bit arrays |
| `ds-map` | Open-addressing maps tuned for footprint (Swiss-table-class, minimal perfect hash for static keys) | hand-tuned linear-scan maps |
| `ds-arena` | Arena/slab allocation, generational indices | omni-cap overlap (review before absorbing) |

Memory-footprint contract is stricter here than in Part 2: every structure
ships a dhat allocation budget (`*.budget` file, roadmap M-5) and a binary
size budget (M-6); footprint regressions gate, not advise. loom models are
mandatory for anything lock-free (`ds-ring` SPSC is the first).

### 3.3 Sequencing

Part 3 starts after A1 lands and A2 begins absorbing: same A-phases as Part 2
(survey already done; seed ds-ring + type-fixed first, they have the strongest
measured demand). The three kits share one CI posture and one bench runner;
the redundancy sweep (M-14) scores all three together.

---

## Part 8: the operations plane (opened 2026-12-04)

The seven concern-planes are built and verified (Parts 1-7, phases
A0-A3 closed 2026-12-04). Part 8 runs the estate as an operation:
dependency health, hygiene automation, adoption measurement, release
breadth, and the Forgejo decision. Ranking rationale: construction is
done, so the marginal value is in breadth, debt-burning, and making
the existing gates load-bearing - not in new kit planes.

| ID | Item | Why | Acceptance |
|----|------|-----|------------|
| O-1 | `kani` input in rust-kit | 18 crates carry cfg(kani) harnesses verified locally; a shared opt-in input makes model-checking scaffold-default | done (2026-12-04): boolean `kani` + pinned `kani-version` (installer asserts) + `kani-args`; per-repo proven shape mirrors type-kit b602de1 / ds-kit 5977fc7 |
| O-2 | dependency-health automation | this week's yank (pin-project-lite) and CVEs (cookie, url, dalek) were handled manually under time pressure | weekly cargo-deny/audit scheduled runs with a runbook; yank detection on lockfiles; response time on the audit page |
| O-3 | hygiene automation | 1,435 committed target/ files, workstation-absolute .cargo/config.toml in 2 repos, tmpfs fills, and orphan processes were all found manually | sys-check extensions: tracked-artifact detection, tmpfs watermark, orphan-process report |
| O-4 | adoption telemetry | M-5/M-6 budget numbers wait on consumers nobody measures | estate-audit extension: declared crates vs actually-depended crates per tier; adoption on the audit page |
| O-5 | release-kit breadth | 1 of 306 repos ever released; M-10 path unexercised at scale | next 5 releases go through release-kit (gate -> SBOM -> publish) |
| O-6 | Forgejo execution (M-4) | ADR-0023 deadline 2027-02-27 | owner reports Forgejo operational 2026-12-09; ADR updated (2f3a5b8); the CI-standby verification remains the ADR's decision |
| O-7 | consumption sweeps | baseline re-recorded 2026-12-04: 9,686 groups (clone-aware method, `docs/redundancy-sweep-method.md`); prior records kept: 13,378 (2026-11-29) and 13,548 (first re-sweep) | quarterly sweep; new byte-identical groups become A2 work items unless registered as known-no-action in the latest sweep doc |
| O-8 | scripted advisory response | fresh RUSTSEC DBs reddened ~20 repos twice in one week, each by hand | done (4f97fc1): scripts/dep-health-fix.py - targeted updates, documented ignores (owner + 90d expiry), vet resync; opt-in fix job in deps-health.yml |
| O-9 | multi-session safety | a stash sweep, a force-push rebase, three sessions on one lockfile in one month | done (2026-12-09): docs/multi-session.md; estate-commit guard (refuses foreign staged paths); sys-check stale-WIP (>48h) detector; fleet-saved 413af13 |
| O-10 | adoption push | M-5/M-6 numbers wait on unmeasured consumers | done (5e4c14b): DEBT list empty (exempt, <30d, or justified); 69.3% measured |
| O-11 | chrono -> jiff | chrono is the last unmaintained-dependency class | owner unsure 2026-12-09; jiff is the documented successor; dated ignores hold; NO deadline |
| Kit freeze | no new kit planes until measured | the last 5 sweeps returned clean for everything the kits own | declared after the lru-policy migrations; the March 2027 sweep is the next gate that can lift it |
Open carry-overs (2026-12-09): EvergreenShims percentile migration
blocked on a stale foreign slice (>48h, sys-check flagged); clawdius
pricing-contract decision (pinned tests in billing.rs document that
the annual "2 months free" discount cancels algebraically and Monthly
truncates - the owner deferred it 2026-12-09 as arbitrary for now);
tailscale enrollment (needs a headscale pre-auth key; the hourly
enroll timer waits for it). Resolved since 2026-12-04: ds-arena and
ds-mpmc published 0.2.0; Forgejo operational per owner; chrono
answered (third-party; jiff is the successor - O-11, no deadline).

### Standing rules additions (2026-12-04)

Blast-radius triage picks the gate tier per change: T1 research/offline
tooling gets lightweight gates; T2 control-plane/risk gets the full
suite plus dirty-machine testing; T3 hot-path/execution gets
asm/synthesis audits, sanitizers, and constraint-space tests (bounds,
overflow, rounding). Money-paths use fixed-point or checked arithmetic
with pinned contracts: no silent overflow, no silent behavior change
(the D1 proration lesson: a pinning test per documented behavior,
contract changes decided by the owner, never refactored silently).

## Session status (2026-12-08)

The redundancy hunt and the estate-wide audit closed. Eleven class
families swept over the tree; three crates created; every audit red
attributed to a lane (ours / pre-existing / concurrent / upstream).

| ID | Status | Evidence |
|----|--------|----------|
| Redundancy hunt (11 classes) | done | docs/algo-survey-2026-12-04.md: numeric, infra, encode/parse, text/web, validation, time/calendar, fileformat, protocol/web, collections, serialization, domain-leaf - every confirmed dup carries a verdict and SHA |
| New crates | done | text-kit (escape/percent/slugify/boundary-safe truncate; 7 consumers; the latent multibyte panic fixed), civil-date (Hinnant core; 6/6 kani), atomic-write-kit (crash-safe persistence; 6 sites incl. 2 tamper chains) |
| Existing kits expanded | done | num-linalg (plychart P1), sheet-core 0.1.2 (kahn_order), loop-retry 0.2.0 (JitterMode), throttle-kit (Tachyon), validkit 1.4.0, shutdown-kit x7 consumers, crypto-primitives/subtle x6 |
| Reclassified after design read | done | double-entry money table: deliberate divergence (Copy ledger ints vs 96-bit decimal), not duplication |
| Estate audit A-D | done | docs/audit-{online,readmes,rigor}-2026-12-05.md: 299 repos swept, README checker scripted, scorecard 111/120 with layering 22/22 (zero cycles), profile README fixed |
| Kani sweep (A3) | done | 18/18 L0 product crates verified, zero real violations; kani input shipped in rust-kit and wired in all 9 kit CIs |
| Part 8 operations plane | open O-1..O-7 | O-1/O-2/O-3/O-4/O-7 done; O-5 release breadth and O-6 Forgejo execution are ongoing |

Open: civil-date consumer migrations (in flight), Tachyon main landing
(in flight), EvergreenShims (blocked on a foreign slice), the owner
decision list (pricing contract, chrono->jiff, machete flip, 14
pre-existing red repos).

## Session status (2026-12-04)

A2 and A3 closed. Council decisions D1/D4/D5/D7 executed; D2 and D3
resolved to staged plans (dalek reachability analysis; wire-kit
substrate frozen).

| ID | Status | Evidence |
|----|--------|----------|
| A3 (kani half) | done | 18/18 L0 crates kani-verified (0.67.0), zero real violations, REQUIREMENTS.md ladders per crate; kani CI rollout: type-kit pilot proven, 8 replications in flight |
| A3 (lean half) | done | math-kit-proofs v0.1.0 (d3dbc5d): 13 theorems, zero sorry, 10 axiom-free, Proofs CI green |
| A2 (percentile sweep) | done | plychart e361a57, CivitForge 414c3b0, aether-core ac825e9, crawlkit ffa6f316, aileron-maint 85ae722; EvergreenShims blocked (foreign slice) |
| A2 (money audit) | done, findings escalated | clawdius x3 + invoice-kit justified-not-absorbed (measured); D1 discovery: the proration chain cancels algebraically - Annual charges FULL list (the "2 months free" x10 never survives), Monthly truncates 2900 -> 2892; behavior pinned by tests (clawdius 6ad724c), the pricing-contract decision filed for the owner |
| D4 (fresco) | archived, retirement trivially safe | fork delta = 1 superseded docs commit (+18 lines); archive docs/FORK-DELTA.md + bundle (fresco-phase3 badeb30); zero code commits |
| D5 (estate.yml) | done | 21 unregistered repos registered (count was 21, not 27), class emptied, audit ERROR 30 -> 7 (remainder pre-existing non-D5); follow-up: ds-arena/ds-mpmc registered as published but absent from crates.io |
| D7 (orphans) | stood down | the 15-process flock died in infra restarts; remainder is a 489MB dev server (spawner: week-old next dev, port 3107) - negligible, left for the owning session |
| hygiene | fixed | num-kit + hash-kit had 1,435 committed target/ files - untracked with .gitignore (0a01e6a, 1e3c251); aileron-maint: yanked pin-project-lite -> 0.2.19 + cookie/url CVE bumps (39a8455, a9020b0) |

## Session status (2026-11-29)

Corrections against this roadmap's first draft: M-7 was already implemented
(`scripts/check-layers.py` + the `layer` job in rust-kit.yml enforce L(n) not
depending on L(n+1)+; the draft's "nothing tests it" claim was wrong).
M-9's API-gating half already existed (`check-features.py` + `feature-compat`
job); the build-matrix half is what landed.

| ID | Status | Evidence |
|----|--------|----------|
| M-1 (canon + CI leg) | done | OMNI-CORE invariant 2 has `bench`; ADR-0022; rust-kit `iai` input gates iai-callgrind counters |
| M-2 (bench runner) | CI side done | rust-kit `bench-runner` input routes the bench job to any labeled runner; workstation self-hosted runner install is the remaining manual step |
| M-3 (audit page) | done | `scripts/notify-audit.py` + test; `.github/workflows/estate-audit.yml` (Mon 06:00 UTC cron) |
| M-4 (Forgejo ADR) | done (proposed) | ADR-0023, decision deadline 2027-02-27 |
| M-5/M-6 (budgets) | done (kit + gate) | alloc-kit 0.1.0 (Tracking allocator, Budget guards, file format); rust-kit `budgets` input runs check-budgets.py; live budget numbers arrive as consumers adopt |
| M-7 (layer linter) | already existed | check-layers.py + rust-kit `layer` job |
| M-8 (machete) | done | rust-kit `machete` job (opt-in input; enabled in the kit repos; tier-A flip still owed a candidates.yml entry) |
| M-9 (feature matrix) | done (residual) | rust-kit `features-matrix` allowed-fail leg (each-feature + minimal-versions) |
| M-10 (release-kit) | done (draft wiring) | `.github/workflows/release-kit.yml`: gate (release-gate.py via .standards) -> SBOM (cargo-cyclonedx) -> publish (trusted publishing) |
| M-11..M-13 | pending | P2 per plan |
| M-14 (redundancy sweep) | done (script) | `redundancy-sweep.py` + self-test; first workstation run records the baseline, then new byte-identical groups fail |
| A0 (survey) | done | docs/algo-survey.md, absorb/retire matrix included |
| A1 (seed crates) | done | algo-kit repo live (accum, search, rng): 22/22 proptests, clippy clean, iai benches build |
| A2 (migration) | done | algo-accum/search/rng + type-fixed/ds-ring/alloc-kit all on crates.io 0.1.0 and composed by estate-integration (`tests/algo_kit.rs` 5 tests, `tests/primitive_kits.rs`, `tests/alloc_gate.rs` zero-alloc gate); CI green on the composition |
| Part 3 seeds | done | type-kit `type-fixed` (98.0% lines, oracle Some-path pinned) + ds-kit `ds-ring` (97.0% lines, loom 2/2) + alloc-kit (91.4% lines) live, registered, vet stores green; A2 composition queued behind crates.io rate-limit windows |

## Part 4: the encoding standard (E-items)

Complementary to the estate.data v1 mandate (AGENTS.md): estate.data
governs persisted runtime STATE (JSON envelope, atomic writes, kind-
validated loads); enc-kit governs WIRE frames (SBE vocabulary, hostile-
buffer decode). A state file is never a wire frame and vice versa; a
tool persisting state uses clawdius-core::datafmt (or scripts/datafmt.py),
and a tool speaking on the wire uses enc-kit.

Wire-format code duplicated per crate (survey: 5 SBE-family
implementations, drift between wire-kit and omni-sbe on endianness and
no_std) is now governed by one canonical kit. ADR-0024 records the
decision: FIX SBE is the estate wire base (two implementations already
speak it; the standard beats a third in-house format), `enc-kit` is the
L0 leaf that owns the byte layer, and hand-rolled `*_at`/`*_bytes`
primitives are prohibited in new code (format-parity forks exempt).

| ID | Status | Evidence |
|----|--------|----------|
| E-1 (ADR + standard) | done | ADR-0024 (amended after measuring: wire-kit is mandate-locked zero-dep, omni-sbe has no frame decode yet); enc-kit SPEC.md carries the normative byte-order/bounds/extension sections |
| E-2 (kit seeds) | done | enc-kit published 0.1.0: `enc-fixed` (checked fixed-width primitives, both endiannesses, no_std, all-or-nothing writes) + `enc-sbe` (SBE header/group/varData on enc-fixed); oracle caught an all-or-nothing violation in its own reference form; 15 tests green |
| E-3 (wire-kit migration) | owner decision | wire-kit's manifest mandates zero estate deps (edge-format leaf); consolidation requires relaxing that mandate in a new ADR |
| E-4 (omni-sbe) | forward absorb | omni-sbe's future header decode (pillar VI/K6) builds on enc-sbe; its ladder kernel is a performance surface, exempt per ADR-0024 |
| E-5 (composition) | done | estate-integration `tests/enc_kit.rs` (3 tests, both orders, hostile-buffer refusals); pins =0.1.0 |

## Part 5: A2 absorption ledger (continuously updated)

Absorptions executed against the A0 survey matrix; each row is a repo
migration with tests green and CI verified.

| Survey candidate | Absorbed into | Status | Evidence |
|------------------|---------------|--------|----------|
| omni-tick partition_point rewrite | algo-search 0.2.0 | done | os-core 5d5b5c9: `partition_point_ts` delegates; `range()` differential-tested vs linear scan |
| vane SpscRing (padded Vyukov) | ds-ring 0.2.0 | done | ds-ring f480e62 (canonical, stricter loom), vane 1d877bd8 (re-export shim); loom found + fixed the CAP-1 sequence-collision lost update |
| clock-kit LatencyRing | ds-ring | blocked (measured) | SampleRing's `Option<u64>` slots double the footprint of LatencyRing's `[u64; CAP]` on a constrained-stack crate; needs a footprint-neutral slot representation (ds-ring backlog) before migration |
| accessctl: test-only xorshift64* walk driver | algo-rng 0.2.0 | done (2026-11-30) | accessctl 7388164: dev-dep swap; replayability needs determinism, not a private algorithm |
| plychart thread-local xorshift128+ | algo-rng 0.2.0 | done (2026-11-30) | plychart 4925d98: the algorithm leaves, the global surface stays; all-zero seed maps to a documented fallback instead of the degenerate zero stream |
| plychart naive GARCH/Pearson folds | algo-accum 0.2.1 | done (2026-11-30) | plychart d569232: Neumaier on Pearson's three sums, covariance means, and the log-likelihood; the survey's numerical-risk finding closes for plychart. algo-accum gained the incremental `Neumaier` struct (0.2.1, additive) for loop-shaped terms |
| fresco x2 PRNGs | algo-rng | blocked | fresco-phase3 is a snapshot fork (survey: every fix lands twice); the absorb direction is retiring the fork, an owner decision |
| ferro gear_table LCG | - | justified, measured | FastCDC ATC'16 reference construction: the table seed stream is part of the external algorithm's parity, like sqlite-btree |
| latent-oracle-data zobrist splitmix | - | justified, measured | bit-identical to the engine's src/types.hpp: the splitmix stream IS the interop contract |
| trade-tester tick search (amm-core v3) | - | justified, measured | Uniswap V3 TickMath parity port (an external standard like sqlite-btree/pgrust-fork); absorbing would risk divergence from the on-chain reference for ~8 lines |
| invoice-kit Decimal, clawdius cents x3 | type-fixed | justified, measured (2026-12-03) | audit-only: invoice-kit is already typed via `double-entry` 0.1.1 (Amount = i64 minor units, exact, no hand-rolled Decimal). clawdius x3 all fail the migrate rule with measurement: billing.rs:293 is an exact integer-cents chain (Fixed<2> mul/div would change truncation semantics in a billing path with no driving defect - documented in code, clawdius 353e98c); usage.rs:203 + admin.rs:569 are f64 display bridges at the serde/JSON boundary (UsageRecord.cost_usd is Serialize/Deserialize f64; admin emits JSON numbers - string Display would break API shape). The cents stores themselves are exact (AtomicU64/i64). Flagged for owner: the monthly proration truncates (Pro 2900 -> 2892, `12*floor(p/12)`) - pre-existing published price behavior, unchanged |
| wire-kit + omni-sbe primitives | enc-kit | E-3/E-4 | Part 4 |
| 8-9 percentile copies | algo-stream 0.2.1 | done (2026-12-03) | algo-kit 24393da: the canonical leaf (integer-exact + float-q contracts, u128-exact rank math - the differential suite caught a saturating form returning MAX/den); clock-kit e096f90 + flag-kit 18f7be2 absorbed (2026-11-30); estate-integration composition green. Per-repo sweep: plychart e361a57 (var/regime/copula/montecarlo → nearest_rank(_fraction); ceil-shift documented, 320 tests green); CivitForge 414c3b0 (5 sites incl. the health_window nearest-rank duplicate); aether-core ac825e9 (cold_start_p50/p90/p99; 1429-site CI green on hosting01); crawlkit ffa6f316 (Reservoir::percentile → nearest_rank(sorted,p,100), the exact integer contract); aileron-maint 85ae722 (FrameStats p50/p95/p99 + p99_latency_ms; 647 tests green on hosting01, CI green). EvergreenShims: blocked (concurrent session's in-flight slice holds the tree incl. Cargo.lock; site is a test-only hand-roll, re-run when the tree frees) |

### Tracked upstream findings (2026-11-30, owner scope)

- **accessctl deny red**: RUSTSEC-2026-0620 (curve25519-dalek AVX-512
  scalar-mult, affects 1.1.0-5.0.0; accessctl's tree pins 4.1.3 via
  jsonwebtoken 11 -> tokenkit 1.x). The vulnerable backend is not
  reachable from dalek 4.x (no AVX-512 feature there), but the fix is a
  tokenkit release against dalek 5.1.0: a cross-repo semver decision.
  Everything else in accessctl's CI is green.
- **plychart CI red**: the wasm browser test `interaction_touch_and_pinch`
  (viewport count after zoom) has failed on main since at least 2026-11-25,
  i.e. before any A2 commit touched the repo. Chart-interaction logic,
  not the absorbed crates. The absorb deltas themselves (rng/accum) pass
  the full native workspace (173 + 121 tests).
- **flag-kit CI red**: pre-existing since 2026-10-31 - a feature-compat
  R2 finding (a `chrono`-gated public field on a non-`#[non_exhaustive]`
  struct) plus the chrono-unmaintained advisory. The A2 delta (gate p99
  via algo-stream) passes vet/check/test/clippy locally; note a second
  session is also pushing to this repo.
- **clock-kit CI red (fixed 2026-11-30)**: a committed `.cargo/config.toml`
  pointed runners at the fleet-absolute target dir (accessctl-incident
  class); removed c96dde5. The algo-stream absorb itself was green.

## Part 6: the concurrency and mathematics kits (P- and X-items)

Two new kits, founded on the same law-first contract (ADR-0025,
ADR-0026). pipe-kit composes the existing leaves into the pipeline
skeleton every concurrent stage graph inherits; math-kit founds the
estate's mathematical abstractions with their laws as executable tests
and honesty about which proof tier backs each claim.

| ID | Item | Status | Evidence |
|----|------|--------|----------|
| P-1 (pipe-kit standard) | ADR-0025: bounded handoffs over ds-ring, runtime-portable async (raw wakers), arenas for payload lifetimes, budgets via alloc-kit | done | docs/adr/0025 |
| P-2 (pipe-kit seeds) | handoff primitives + stage contracts | done (2026-11-30) | pipe-kit 0.1.0: pipe-handoff (Handoff<T, CAP, P> over ds-ring; DropOldest + YieldBackpressure as type-level policies; oracle-differential; published 0.1.0, composed in estate-integration tests/enc_kit.rs). Async waker plumbing = P-4 |
| P-3 (ds-arena) | region arena for pipeline payloads (Part 3 backlog item moves here) | done (2026-11-30) | ds-kit b53ff3d: ds-arena (u64-word chunks, bytemuck byte view, floor-to-word budget accounting, MAX_ALIGN 8 documented as the u64-storage contract) + ds-mpmc (Vyukov bounded MPMC, sanctioned unsafe, loom 3/3). pipe-kit consumes on demand |
| P-4 (async waker handoff) | raw-waker blocking on the handoff, loom-modeled | done (2026-11-30) | pipe-async 0.1.0 (published, composed): AsyncChannel<T, CAP> - register + re-check waker protocol, close semantics. The loom model found a real lost wakeup on the close edge (close landing between recv's attempt-1 and registration parked the future forever); the step-3 re-check now covers the closed flag on both futures. Loom 3/3. T: Unpin documented as the v0.1 limitation (no-unsafe posture rules out pin-projection) |
| X-1 (math-kit standard) | ADR-0026: laws are the API, witnesses by construction, three-tier proof honesty | done | docs/adr/0026 |
| X-2 (math-cat) | categories, morphisms, injective witnesses, algebraic hierarchy | done (2026-11-30) | math-kit 0.1.0: math-cat (ed16dc0): Injective sealed witnesses (construction tier); Semigroup/Monoid/Group/Category law harnesses (property-test tier, behind the `laws` feature); lean tier claimed (2026-12-03): math-kit-proofs v0.1.0 (math-kit d3dbc5d) - fold laws, group right-inverse derivation, category laws; 10/13 theorems axiom-free, CI-gated zero-sorry + axiom sweep |
| X-3 (math-graph) | CSR graphs, vertex/edge invariants, reachability | done (2026-12-03) | math-kit 0.1.0: math-graph (CSR, reachability algebra, Warshall oracle, law harnesses - property-test tier); lean tier (math-kit-proofs v0.1.0, d3dbc5d): reflexive-transitive closure, step-monotonicity, least-fixpoint minimality (why the Warshall oracle is exact); Proofs CI green |

## Part 7: the rigor-aid kits (R-items)

Benchmarking and testing rigor get kits too: the patterns this program
kept re-implementing inline become shared leaves.

| ID | Item | Status | Evidence |
|----|------|--------|----------|
| R-1 (test-kit) | async executor probes (the busy_block_on/noop-waker pattern), poll assertion helpers, deterministic test paths | done (2026-11-30) | test-kit 0.1.0 (published, composed in estate-integration): busy_block_on (pins internally, async blocks work), noop contexts, poll_once -> Option (assert_ready/assert_pending). Panics are the assertion signal (dev-dep contract); probe self-tests in-lib lift coverage to 94% |
| R-2 (bench-kit) | deterministic fixture builders (no-RNG arithmetic chains, hostile patterns), bench-time assertion helpers, alloc-budget integration | done (2026-11-30) | bench-kit 0.1.0 (published, composed): bytes/seeded_bytes/sorted_u64/ramp_bytes/indices_u64: deterministic by construction, coverage properties (odd strides touch every value) |
| R-3 (fuzz-kit pattern) | cargo-fuzz harness template + first targets | done (2026-11-30) | enc-kit e2d27c8: enc-sbe decode_frame target (no-panic at every offset, header roundtrip identity); the pattern generalizes: one fuzz crate per hostile-input crate, exclude from parent workspace |

## Standing rule for both kits

No trait merges without its law harness; no claim without its proof
tier (construction witness, property test, or Lean). pipe-kit never
re-implements a lock-free queue; math-kit never ships an abstraction
whose laws it cannot state.
