# PF: profiling artifacts, their storage, and what they prove

> **Status: PROPOSED (v0.1.0, 2026-12-15).**
> **Version: v0.1.0.** First standard for profiling evidence: an audit on
> 2026-12-15 found flamegraph, samply, and perf record named nowhere in canon,
> so profiling knowledge died with each session.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | T2, T3 (T1 when a profile drives a decision) |
| Oracle | none (declared; the gate arrives with bench-hub's profile store) |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every CPU profile captured to justify an optimization, an ADR on a
hot path, or a regression investigation in an estate crate, plus the derived
views (flamegraphs, summaries) quoted from it. Allocation and heap profiles
follow the same rules when they are cited as evidence.

Out of scope: continuous production profiling and its telemetry (the
observability plane, ADR-0028), benchmark harness design (MS-2, MS-13), and
wall-clock threshold gates (the `feed` evidence class excluded by
`docs/MEASUREMENT-STANDARD.md`).

## The failure this addresses

A profile is the only evidence that says *where* cost lives, and it is the
easiest evidence to lose. A flamegraph pasted into a chat, a `perf.data` named
`perf.data.old`, an SVG whose command line nobody recorded: each of them is
unreproducible the moment the session ends, and an unreproducible profile
cannot be reviewed, re-run, or trusted.

The second failure is misreading. Flamegraph widths are inclusive, so a wide
frame is credited to a function that may only call the real cost. cachegrind
models a cache hierarchy in one thread, so an iai-callgrind number is quoted
as proof of a contention fix it cannot see. Both mistakes survive review
because the artifact looks authoritative.

## Requirements

Every requirement names its evidence class (SM-4): `GATE` (executable check
decides), `TEST`, `MEASURE`, `REVIEW`.

### When to profile

- **PF-1** (`REVIEW`) Profile before an optimization claim that exceeds the
  noise floor. A claim that a change made code faster names the profile that
  identified the cost it removed. The floors are bench-hub's per-source floors
  (criterion 2%, iai 0.5%, `docs/bench-hub.md`); a delta below the floor is the
  floor, not a result (MS-13(d)).
- **PF-2** (`REVIEW`) Profile before an ADR proposes a hot-path change. A T3
  change, or a T2 change on a latency-sensitive path, cites at least one PF
  artifact in its Context. An ADR without a profile is a hypothesis and is
  labelled one.
- **PF-3** (`REVIEW`) Baseline first, delta second, same conditions. Capture
  the before profile on the same workload, tool, flags, and host as the after
  profile. A profile of only the changed code cannot attribute the change.
- **PF-4** (`REVIEW`) Deterministic-first. Counters decide acceptance;
  sampling attributes. If the question is "did this get more expensive"
  (instruction count, cache misses, branch misses), iai-callgrind (or `perf
  stat` where iai does not apply) is the evidence. If the question is "where
  is the time", `perf record -g` or samply is the evidence. A sampling profile
  never accepts an optimization on its own; a counter profile never explains a
  distribution on its own.

### What to capture

- **PF-5** (`REVIEW`) Tool per question:
  - `iai-callgrind`: deterministic counters for Rust bench targets (MS-5);
    the default for acceptance.
  - `perf record -g`: native attribution with a call graph; the default for
    "where".
  - samply: the same sampling data when perf permissions are unavailable
    (`perf_event_paranoid`) or the profile must be shared as a UI artifact.
  - `perf stat`: counters iai cannot see (context switches, page faults,
    per-core cycles) or non-Rust binaries.
  - `perf c2c`: the only allowed tool for a coherence or false-sharing claim
    (CL-11).

  A profile names which tool produced it. A flamegraph of unknown provenance
  is not evidence.
- **PF-6** (`REVIEW`) Profile the shipped profile. Capture the release build,
  with the features production uses and debug symbols kept (split debug is
  fine; stripping is not, until after capture). A debug-build profile ranks
  code that does not exist in the shipped binary.
- **PF-7** (`REVIEW`) Capture the call graph. `perf record -g` with an
  explicit `--call-graph` (dwarf or fp), and symbols resolved from the
  recorded binary. A flat profile can rank symbols but cannot answer "which
  caller". Inlined frames and missing symbols are stated as limitations, not
  silently trusted.
- **PF-8** (`REVIEW`) Record the workload and the host. The metadata names the
  exact command, input scale, generator and seed, duration or sample count,
  CPU model, core affinity (taskset), governor, kernel version, and
  `perf_event_paranoid`. A profile whose workload is "some data" is not
  reproducible (MS-13(a)).
- **PF-9** (`MEASURE`) Sample adequacy. A hot-symbol claim states its sample
  count. Symbols whose share is a few dozen samples are anecdote, not a rank.
  Short runs are repeated until the count is adequate, or the profile is
  labelled anecdotal.

### How to store

- **PF-10** (`REVIEW`) The metadata record. Every stored profile carries a
  record in the estate data envelope (estate.data v1, `docs/data-envelope.md`),
  kind `bench-hub.profile` (matching `bench-hub.result`), with: tool and version, the verbatim command
  line, commit SHA and dirty state, binary sha256 (`scripts/buildinfo.sh`'s
  digest), the workload and host fields of PF-8, the sample count, and the
  content hash of the raw artifact (sha256 in v1; see PF-11). The record is the profile's identity; the
  raw bytes are its payload.

  ```json
  {"fmt":"estate.data","ver":1,"kind":"bench-hub.profile",
   "updated_at":"2026-12-15T00:00:00Z",
   "data":{"tool":"perf","tool_version":"6.12.4",
     "command":"perf record -g --call-graph dwarf -F 999 -- ./target/release/svc --bench ingest",
     "commit":"<40-hex>","dirty":false,"binary_sha256":"<64-hex>",
     "workload":"ingest, 1e6 records, seed 7",
     "host":{"cpu":"<model>","kernel":"<uname -r>","taskset":"0-7",
       "governor":"performance","perf_event_paranoid":1},
     "samples":18422,"raw_sha256":"<64-hex>"}}
  ```

- **PF-11** (`REVIEW`) Store by content hash. Raw artifacts are addressed by
  their SHA-256 content hash (v1: `sha2`, FIPS-available and wasm-safe) under
  `profiles/blobs/<sha256>` in bench-hub's results dir (shipped 2026-12-15,
  bench-hub `profile` subcommand, 4064a6e). Identical blobs deduplicate; the
  metadata record is keyed by the same hash. The cas-kit layout (BLAKE3) is
  the substrate for a future multi-writer store, recorded here as the
  direction, not the v1 requirement. No ad-hoc names
  (`perf.data`, `flamegraph-2.svg`, `profile-final-final.svg`). A hash is
  immutable: a re-capture or a mutation is a new artifact with a new hash,
  never an overwrite.
- **PF-12** (`REVIEW`) What is committed. The metadata record is committed
  next to the decision that used it (an ADR attachment, `docs/profiles/`, or
  the PR body for a non-ADR change). The raw profile is never committed to a
  source repo: it goes to the profile store (bench-hub, not built yet) or is
  attached to the PR or issue. Derived views (flamegraph SVG, summary tables)
  are regenerable output and cite the raw hash; they are not the artifact.

### What a profile may and may not prove

- **PF-13** (`REVIEW`) Sampling bias is stated. Samples are event-driven: a
  function that blocks, sleeps, or is inlined into its caller is attributed by
  where the sample lands, not by wall-clock cost. Kernel versus user split,
  missing frames, and short runs all skew shares. A profile-based decision
  names the bias that could change it.
- **PF-14** (`REVIEW`) No coherence model. iai-callgrind (cachegrind) models
  caches in one thread: no coherence protocol, no memory ordering, no
  contention. It cannot prove a false-sharing fix or a lock-free win (CL-11).
  That claim needs `perf c2c` or a controlled wall-clock benchmark.
- **PF-15** (`REVIEW`) Inclusive is not exclusive. Flamegraph widths are
  inclusive: a wide frame means time somewhere in its subtree, not in that
  function. Only self (exclusive) time is a per-function cost. Recursion and
  shared callees collapse into one frame, so two call paths merge. A claim
  quotes exclusive time and says which it quotes.
- **PF-16** (`REVIEW`) Attribution, not acceptance, and not correctness. A hot
  frame is a candidate: only a controlled benchmark (MS-13) accepts the fix,
  and Amdahl's law bounds what removing it can buy at the measured share. A
  profile never proves a change correct.

### Review rule

- **PF-17** (`REVIEW`) A performance claim names its artifact hash. Every
  commit, PR, or ADR that asserts a performance change cites the profile's
  content hash and the metadata record path. A claim without a hash is not
  reviewable and is a finding, the same way a hand-transcribed bench number is
  (MS-10).
- **PF-18** (`REVIEW`) Retention. A profile cited by an ADR is retained as
  long as the ADR is active. A rejected optimization keeps its evidence
  (MS-11); deleting the artifact that justified a decision deletes the
  decision's audit trail.
- **PF-19** (`REVIEW`) Mechanism-engagement precondition. Before an A/B
  comparison is recorded as an optimization result, the lane proves the
  optimized mechanism ENGAGED under the measurement, with a probe named in
  the record. A probe is mechanism-specific and direct: huge pages show
  `FilePmdMapped`/`KernelPageSize` from smaps; PGO shows profile coverage of
  the hot path (a training workload that never executed the instrumented
  binary through the hot path covers nothing); prefetch hints show the hint
  firing in a hardware counter. A wash (or win) recorded while the probe
  shows non-engagement is a HARNESS result, not an optimization result: it
  must be recorded as "mechanism did not engage", and it cannot be cited
  later as evidence that the technique does not help. Evidence this rule
  exists for: tape-kit file-THP (host `always`, file pages stayed 4 KiB —
  wash was non-engagement), clawdius PGO W8 (training workload ran only
  `--help`; artifact showed ~0% delta).

## What a profile may prove

| Claim | Allowed evidence |
|---|---|
| This symbol dominates | perf or samply exclusive samples, with the sample count |
| Instruction count regressed | iai-callgrind counter, baseline committed |
| Cache behavior regressed | iai-callgrind cache counters (single-core model only) |
| False sharing or contention | `perf c2c` or a controlled wall-clock bench, never callgrind |
| The change is faster | controlled benchmark (MS-13); the profile is attribution only |

## Adoption mechanics

Until bench-hub's profile store exists, records live beside the decision and
raw artifacts in PR or issue attachments, and the index entry is `declared`.
When the store exists, PF-17 becomes a lookup: the cited hash resolves to a
record and a raw artifact, and the gate can fail a claim whose hash does not.
Adoption is measured as records in the store, not as profiles mentioned in
prose.

## What is deliberately NOT here

- Wall-clock thresholds as gates: `feed`-class evidence is excluded by design
  (see `docs/MEASUREMENT-STANDARD.md`).
- Continuous production profiling: that is the observability plane's concern
  (ADR-0028), not an artifact standard.
- Heap profiler choice: allocation profiles are in scope as evidence, but the
  tool choice is per investigation; the record and hash rules are the same.
