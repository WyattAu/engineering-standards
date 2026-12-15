# Measurement standard (MS-1..MS-14)

Status: adopted 2026-12-10, MS-13 and MS-14 added 2026-12-15 · extends OMNI-CORE's 12 invariants without adding a
thirteenth (same mechanism as the estate data envelope and the release profile canon)
· source of capability truth: `docs/catalog/observability-quant-catalog.md` (governed by
ADR-0028) · gates: rust-kit inputs (`iai`, `budgets`, `build-time-budget`, `bench-runner`), alloc-kit
`*.budget` files, percentile-kit `percentile-budgets.toml`, cargo-bloom size diffs.

The rule this standard encodes: **every crate in every repo is measured in every
parameter that applies to its class, or it says out loud which parameters do not
apply and why.** "Not measured" is an allowed state only when documented; it is never
a silent default.

## Blast-radius tiers (inherited from the standing rules)

| Tier | Class | Examples |
|------|-------|----------|
| T1 | research / offline tooling | parsers, docs tools, kits with no runtime consumers |
| T2 | control-plane / risk | daemons, storage engines, security crates, money-adjacent code |
| T3 | hot-path / execution | latency-critical services, kernels, trading paths, lock-free primitives |

Tier is declared per crate in REQUIREMENTS.md (MS-1) and decides which items below
are gating (G), advisory (A), or not applicable (N/A with a reason).

## The items

| # | Requirement | T1 | T2 | T3 |
|---|-------------|----|----|----|
| MS-1 | **Tier declared**: REQUIREMENTS.md states the crate's tier and which MS items are N/A with a reason. A crate with no declaration is T2 by default. | G | G | G |
| MS-2 | **Benches exist and actually run**: any iai/criterion target has `harness = false` where required and the pinned runner version; a bench that silently runs zero benchmarks is a failing gate, not a passing one (the 2026-12-09 estate lesson). | G | G | G |
| MS-3 | **Evidence class per claim**: every performance claim in docs/commit/bench names its class: `counter` (instruction counts, allocation counts), `recorded` (deterministic math over recorded data), `law` (property/kani/Lean), or `feed` (wall-clock, load-dependent). A wall-clock number is always labeled `feed` and never gates deterministic work. | G | G | G |
| MS-4 | **Allocation budget**: `*.budget` file next to the tests, enforced by alloc-kit's Budget guards via the rust-kit `budgets` input. | A | G | G |
| MS-5 | **Instruction-count gate**: iai-callgrind counters via the rust-kit `iai` input, with baselines committed. | A | A | G |
| MS-6 | **Percentile budget**: services and hot paths commit `percentile-budgets.toml` (P50/P99/P99.9 native fields; P99.99 only with >=10k sample windows) and gate with percentile-kit `ensure_pass()`. | N/A | A | G |
| MS-7 | **Binary-size budget**: published or distributed binaries carry a cargo-bloom/bloat cap; size regressions gate. | A | A | G |
| MS-8 | **Law harness**: measurement-sensitive crates (anything producing numbers others consume) carry the applicable L-1..L-19 sections in REQUIREMENTS.md with their proof tiers. Which laws apply is listed, not assumed. | A | G | G |
| MS-9 | **Oracle forever**: every optimized kernel names its oracle (naive reference, test-only), and the differential test runs in CI on every commit. The oracle module is the only survivor of any retirement. | G | G | G |
| MS-10 | **No hand-transcribed numbers**: bench/report output is generated (BudgetReport markdown, estimates.json post-processing) into docs; a copied number without its command is an audit finding. | G | G | G |
| MS-11 | **Honest negative**: an optimization measured and rejected ships its evidence (the simd-tokenizer AVX2 precedent: harness, numbers, verdict in docs). Rejecting is a deliverable; deleting the evidence is not. | G | G | G |
| MS-12 | **Sampling adequacy**: telemetry declares its rate against the shortest period it claims to observe (L-18); trace-sampling estimators disclose efficiency against the Cramér-Rao bound (L-19); distribution reads carry their sample-count tier (L-4). | A | G | G |
| MS-13 | **Bench review**: every bench states (a) input scale and generator, (b) `black_box` discipline, (c) what it is allowed to prove, and (d) a noise floor or a reference to bench-hub's floors. A bench missing any of the four is a review finding, not a number. | G | G | G |
| MS-14 | **Compile-time budget**: per-crate seconds in `budgets/compile-time.toml`, measured from `cargo build --timings`, enforced by `scripts/check-build-time.py` via the rust-kit `build-time-budget` input. A crate over its budget by more than 10% fails. | A | A | A |

## MS-13: the bench review

A benchmark is evidence for exactly one claim, and the review is what makes
that claim legible. Every bench target carries, in its file or its doc
comment:

- **(a) Input scale and generator.** The size(s) benchmarked and how the
  input is produced (a seeded generator, a committed fixture, a parser over a
  named corpus). "Some data" is not an input; a bench whose input changes
  between runs compares nothing.
- **(b) `black_box` discipline.** Inputs and outputs cross
  `std::hint::black_box`, so the optimizer cannot delete the work being
  measured. A bench that constant-folds is measuring the compiler, not the
  code.
- **(c) What it is allowed to prove.** One of: complexity (how cost grows
  with input), micro-op cost (a fixed input, a fixed operation), or tail
  (a distribution's high percentiles, which needs a sample count that can
  support the percentile: L-4 and MS-12). A bench cannot prove more than its
  design supports, and a claim about the wrong class is a finding.
- **(d) Noise floor.** The smallest delta the bench can distinguish, or an
  explicit reference to bench-hub's per-source floors (criterion 2%, iai
  0.5%, `docs/bench-hub.md`). A wall-clock delta below the floor is not a
  result; it is the floor.

MS-13 is the review half of MS-2: MS-2 asks that the bench runs, MS-13 asks
that what it reports can be believed.

## MS-14: the compile-time budget

sccache accelerates a rebuild; it does not bound what a crate costs to
compile. A cold build is what every CI runner, every new contributor, and
every dependency consumer pays, and it grows one convenient generic at a
time. The budget makes that growth visible per crate.

- **File**: `budgets/compile-time.toml`, one `"<package-name>" = <seconds>`
  per crate under `[crates]`. A budget is set from a recorded baseline on the
  runner class that gates it, rounded up, never from a guess, and the PR that
  sets it cites the run.
- **Measurement**: `cargo build --timings` in a throwaway target directory,
  so the report contains real units. Cargo omits fresh units; a warm build
  produces an empty report and would pass without measuring, which is why the
  job does not reuse the target cache.
- **Verdict**: `scripts/check-build-time.py` sums every unit of a package
  (build script, proc-macro, lib, bin) and fails a crate above
  `budget * 1.10`. The 10% tolerance is the runner-variance band, not a
  target to spend.
- **Profile**: the default debug build. Test and bench compilation is a
  different number and is not claimed here.
- **Class**: a resource budget like MS-7 (binary size), not a runtime
  performance claim: it gates a build artifact on a fixed runner class, and
  it is advisory for its first loop (the `build-time-budget` input ships
  `continue-on-error`) until the estate has a baseline.

## Adoption mechanics

- rust-kit carries the inputs; a repo turns an item from A to G by enabling the input
  in its workflow. Advisory for exactly one loop, then it graduates (OMNI-CORE rule).
- The quarterly adoption census (ROADMAP.md 27Q4-S2 pattern) publishes per-item
  adoption percentages on the audit page; a standard adopted by zero repos is
  `declared`, not `gated`, in STANDARDS-INDEX.
- New capability entries land in the catalog (ADR-0028 registry pattern) and are
  projected into kit SPECs; this standard only names the requirement families, so it
  does not churn when the catalog grows.

## What is deliberately NOT here

- Wall-clock thresholds as gates for runtime performance: `feed`-class evidence is excluded by design (see
  the quant workshop roadmap's time-gate-free contract). Timing lives in the
  infrastructure plane (benchmark-hub, VictoriaMetrics) with human-owned thresholds.
  Compile time (MS-14) is a build resource budget, not a runtime claim.
- Per-crate bespoke checklists: the catalog is the detail source; this standard is the
  binding floor.
