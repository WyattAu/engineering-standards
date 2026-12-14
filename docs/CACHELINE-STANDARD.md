# CL: cacheline matching and false-sharing discipline

> **Status: PROPOSED (v0.1.0, 2026-12-14).**
> **Version: v0.1.0.** First standard for a concern the estate already practiced
> in code but had no written rule for.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `scripts/check-cacheline-discipline.py` |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every Rust type or allocation whose fields are written by more than
one thread, or by one thread while another reads a neighbouring field: metric
counters and gauges, histogram buckets, exemplar slots, queue cursors,
per-worker and per-shard statistics, and any lock-free structure.

Out of scope: allocator internals, kernel data structures, and runtime false
sharing measurement, which needs `perf c2c` and is named as a gap in
`docs/adr/0028-extended-observability-plane-and-law-harness.md:124-126`. This
standard is the static, deterministic half.

## The failure this addresses

Two independent writers that touch different fields on the same 64-byte line
serialize each other through the coherence protocol: every write invalidates
the line for the other core. The fix is layout, not synchronization, and its
absence is invisible in tests because the program is still correct, only
slower.

The estate already carries the fix in several places, with the same shape
copied by hand:

| Precedent | What it does |
|---|---|
| `metrics-kit/src/padding.rs:8` | `#[repr(align(64))] pub struct CachePadded<T>(pub T)` |
| `metrics-kit/src/counter.rs:18`, `metrics-kit/src/gauge.rs:12` | each counter handle is `Arc<CachePadded<AtomicU64>>` |
| `metrics-kit/src/histogram.rs:105-111` | per-bucket `Vec<CachePadded<AtomicU64>>`, sum and count padded |
| `metrics-kit/src/exemplar.rs:36-43` | every exemplar slot field is its own `CachePadded<AtomicU64>` |
| `percentile-kit/src/padding.rs:9`, `src/tracker.rs:74` | same type; the write index is padded away from the slots |
| `ds-kit/crates/ds-ring/src/lib.rs:255-260` | `#[repr(align(64))] struct PaddedCursor(AtomicUsize)`; producer and consumer cursors separate |
| `actor-kit/src/scheduler.rs:128-144` | `#[repr(align(64))] struct WorkerStats`; consecutive `Arc` allocations otherwise land 48 bytes apart |
| `uring-kit/src/relay.rs:19-21` | `#[repr(align(64))] struct Padded(AtomicUsize)`; the two ring cursors never share |

Four estate crates each defined their own padding wrapper (metrics-kit,
percentile-kit, ds-ring, uring-kit), and actor-kit aligns a stats struct
directly. That duplication is why the rules exist: the next crate should import
the L0 type, not copy it a fifth time.

## Requirements

Every requirement names its evidence class (SM-4): `GATE` (executable check
decides), `TEST`, `MEASURE`, `REVIEW`.

### Cacheline size

- **CL-1** (`REVIEW`) The assumed cacheline is **64 bytes on x86_64 and
  aarch64**, the two targets the estate documents. A layout comment that pads
  for a cacheline states the number and the targets. Precedent:
  `metrics-kit/src/padding.rs:5-8` ("each metric owns its own cache line on
  x86-64 and aarch64").
- **CL-2** (`GATE`) An alignment other than 64 is legal only for a named target
  and only with a comment naming the target and the source of the number. The
  only in-tree example is ported code, not estate-authored:
  `tokio-wasm/src/util/cacheline.rs:13-64` aligns 128 on x86_64/aarch64/
  powerpc64 (Intel's spatial prefetcher pulls 64-byte line pairs), 32 on
  arm/mips, 256 on s390x, and 64 elsewhere. Estate kits do not follow it
  without a measurement. The checker reports a non-64 `repr(align(N))` that has
  no comment above it (CL-B).

### What to pad

- **CL-3** (`GATE`) Padding is the dedicated type `CachePadded<T>` from the L0
  kit (`metrics-kit/src/padding.rs:10`, re-exported at `src/lib.rs:111`;
  `percentile-kit/src/padding.rs:10`). An ad-hoc `[u8; 64]` array, a hand-rolled
  `#[repr(align(64))]` wrapper in a new crate, or a `_pad: [u64; 8]` field is a
  finding. The checker flags `[u8; 64]` (CL-C).
- **CL-4** (`GATE`) Independently written atomics are padded: a hot counter,
  gauge, or sequence number that one thread writes while another writes a
  neighbour is wrapped in `CachePadded`. Precedent:
  `metrics-kit/src/counter.rs:15-21` ("Recording is a relaxed `fetch_add` on a
  cache-line-padded atomic").
- **CL-5** (`REVIEW`) Pad across allocation boundaries, not only inside a
  struct. Two `Arc`-allocated stats blocks can share a line even when no field
  is logically shared; the fix is an alignment on the allocation's type.
  Precedent: `actor-kit/src/scheduler.rs:128-138` (16-byte `Arc` header plus
  three 8-byte counters, allocations typically 48 bytes apart).
- **CL-6** (`REVIEW`) Producer state and consumer state never share a line.
  The two cursors of an SPSC structure are each padded to their own line.
  Precedent: `ds-kit/crates/ds-ring/src/lib.rs:210-215`, `:246-250`,
  `:255-260`; `uring-kit/src/relay.rs:19-27`.
- **CL-7** (`REVIEW`) Per-bucket, per-shard, or per-slot counters are padded
  element by element, and the memory cost is stated where it is paid. The
  histogram precedent is explicit: `B x 64B` instead of `B x 8B`, and the point
  is that hot buckets on different threads stop invalidating each other
  (`metrics-kit/src/histogram.rs:104-111`).
- **CL-8** (`REVIEW`) Fields are ordered by access pattern: read-mostly fields
  first, then each hot writer's state isolated. A read-mostly mask or a config
  value sits with the reader's data, not between two writers. Precedent:
  `ds-kit/crates/ds-ring/src/lib.rs:240-252` (mask, then padded head, padded
  tail, then the shared slot buffer).
- **CL-9** (`REVIEW`) Padding does not substitute for a better algorithm.
  Fields written by the same thread, or contended through the same CAS, gain
  nothing from separation. `ds-kit/crates/ds-mpmc/src/lib.rs:59-72` ships
  CAS-based cursors without padding: every producer already contends on the
  same enqueue cursor, so the win there is the sequence protocol, not layout.
  Padding is for *independent* writers.

### Verify

- **CL-10** (`TEST`) A padded type carries a layout assertion:
  `size_of::<CachePadded<u64>>() >= 64` (`metrics-kit/src/padding.rs:34`,
  `percentile-kit/src/padding.rs` test module).
- **CL-11** (`TEST`) A lock-free structure's protocol is model-checked under
  loom before its layout is tuned (`ds-kit/crates/ds-ring/tests/loom_spsc.rs`,
  `percentile-kit/src/loom_tracker.rs`). Loom explores interleavings, not
  coherence, so it proves the protocol, not the padding; the padding is
  justified by the benchmark (`ds-kit/crates/ds-ring/benches/iai.rs`) or by
  `perf c2c` on the real workload.
- **CL-12** (`REVIEW`) NUMA: a counter that one worker writes stays on the
  worker's node. Per-shard counters are allocated per shard and padded
  (CL-7); a single unpadded array that lands every shard's counter on one line
  defeats both the padding and the node placement. The estate measures NUMA
  effects through the P-4 node counters
  (`docs/catalog/observability-quant-catalog.md:60`); no placement policy is
  gated yet.

## The audit rule

The static audit is `scripts/check-cacheline-discipline.py`, advisory. It
reports three red flags:

| Flag | Pattern | Rule |
|---|---|---|
| CL-A | two adjacent atomic fields in one struct, neither padded nor separated by a pad field | CL-4 |
| CL-B | `#[repr(align(N))]` with `N != 64` and no comment above the attribute | CL-2 |
| CL-C | an ad-hoc `[u8; 64]` padding field | CL-3 |

A finding is triaged, not ignored: fix it, or leave a comment on the field
stating why the atomics are not independently written (CL-9). The audit is the
deterministic half named by P-3 in the observability catalog
(`docs/catalog/observability-quant-catalog.md:59`, "static CachePadded layout
audit"); the runtime half is `perf c2c`
(`docs/adr/0028-extended-observability-plane-and-law-harness.md:124-126`).
