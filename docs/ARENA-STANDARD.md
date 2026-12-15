# AR: arena and slab allocation

> **Status: PROPOSED (v0.1.0, 2026-12-15).**
> **Version: v0.1.0.** First standard for allocation lifetime: the estate
> already ships arenas, pools, and interners, but had no written rule for
> when an arena is required, when it is the wrong tool, and how its win is
> measured.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | T1, T2, T3 |
| Oracle | none (declared; allocation evidence via alloc-kit and iai) |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every estate crate that allocates more than one object per logical
unit of work: parsers, request handlers, pipeline stages, rings and queues,
actors, and anything that owns a buffer pool.

Out of scope: allocator internals (alloc-kit's tracking allocator is the
instrument here, not the subject), OS page policy (HUGEPAGES-STANDARD decides
per mapping), and which container a type uses inside one arena. This standard
decides **where an object's lifetime comes from**, not how it is laid out.

## The failure this addresses

Per-object allocation turns one logical operation into hundreds of
thousands of allocator calls. A 10 MB source parsed into a dense AST is on
the order of 10^5 to 10^6 nodes; each `Box` node or owned `String` pays a
header, a free-list operation, and a matching free, and the allocator traffic
becomes the parse. An arena reduces the whole unit of work to a cursor bump
and one reclaim at the end, and the win is measurable in `total_allocs`, not
just felt.

The estate already practices this in four places, each with its own shape:

| Precedent | What it does |
|---|---|
| `a2l-parse/src/string.rs:30` | `Sym(u32)` handles into one interned blob: parsing a database performs no per-token allocation |
| `ds-kit/crates/ds-arena/src/lib.rs:60` | region arena with a hard byte budget; `reset` reclaims a whole frame |
| `pipe-kit` (ADR-0025 decision 4) | pipeline payloads that borrow come from a region declared up front |
| `actor-kit/src/memory_pool.rs` | fixed-size arena plus a free list for per-actor blocks |

Four shapes, one question: who owns the lifetime. The rules below answer it
per workload class instead of per crate.

## Workload classes

The class decides the tool. A crate states its class (AR-1), and the class
picks the row:

| Class | Lifetime | Tool |
|---|---|---|
| Parse tree / AST | one parse | region arena, reset per parse |
| Request scratch | one request | region arena, reset per request |
| Ring or queue payload | one stage or frame | region arena owned by the consumer |
| Fixed-size recyclable block | slot reused many times | slab or pool with a free list |
| Long-lived heterogeneous state | process lifetime, per-entry lifetimes | typed heap |

## Requirements

Every requirement names its evidence class (MS-3): `GATE`, `TEST`,
`MEASURE`, `REVIEW`.

### Classify

- **AR-1** (`REVIEW`) A crate that allocates per logical unit of work states
  its allocation-lifetime class in REQUIREMENTS.md next to its MS-1 tier:
  region, slab, or heap with a reason. No class, no arena claim.

### When an arena is mandatory

- **AR-2** (`REVIEW`) A parser whose input can exceed **10 MB** allocates its
  AST nodes, strings, and side tables from one arena per parse. Nodes carry
  indices or borrowed handles, not `Box`/`Arc` per node. Below 10 MB the
  choice is measured (AR-19), not assumed. Precedent for the string half:
  `a2l-parse/src/string.rs` interns every identifier into one blob addressed
  by `Sym` handles.
- **AR-3** (`REVIEW`) Per-request scratch in a service comes from a
  per-request arena that is reset when the request ends. A request path does
  not allocate its scratch one `Vec` at a time and hand each one to the
  allocator to free.
- **AR-4** (`REVIEW`) A ring or queue payload that outlives the producing
  stack frame is allocated from a region owned by the stage or frame that
  consumes it (ADR-0025 decision 4), never as an individual box whose free is
  the consumer's job. The ring hands off a handle into that region.
- **AR-5** (`REVIEW`) Batch, tick, and frame processing allocates from one
  arena reset at the frame boundary, so the pipeline's frame and the arena's
  lifetime are the same object.

### When it is the wrong tool

- **AR-6** (`REVIEW`) Long-lived heterogeneous state (config, registries,
  caches with per-entry independent lifetimes, connection state) uses the
  typed heap. An arena there makes every entry live until reset: a leak with
  extra steps. `actor-kit`'s pool is for fixed-size per-actor blocks, not the
  actor's arbitrary state (`actor-kit/src/memory_pool.rs`).
- **AR-7** (`REVIEW`) An object that crosses a thread boundary does not
  outlive its arena. If a consumer on another thread can still hold it when
  the producer resets, the object is owned heap (`Arc`, `Box`) or a slab slot
  with an explicit handoff. `ds-arena` is `&mut self` single-owner
  (`ds-kit/crates/ds-arena/src/lib.rs`); it is not a lock.
- **AR-8** (`REVIEW`) An arena is not applied to a handful of allocations:
  fewer than roughly 100 objects per unit, or a single buffer, does not repay
  the 4 KiB chunk floor (`ds-arena` `DEFAULT_CHUNK`) and the reset
  bookkeeping. Measure it (AR-19) or leave it on the heap.

### Substrate

- **AR-9** (`REVIEW`) Region arenas are `ds-arena`
  (`ds-kit/crates/ds-arena`) or a documented equivalent behind the same
  contract: hard byte budget, honored alignment, bulk reset. A new
  hand-rolled bump arena is a finding unless `ds-arena` cannot express the
  contract, and the gap is written in REQUIREMENTS.md. `pipe-kit`'s local
  arena exists only because `ds-arena` had not landed (ADR-0025 consequence).
- **AR-10** (`REVIEW`) Parse trees may use a bumpalo-style typed arena when
  the tree has one owner and drops as a whole; AST strings and vectors use the
  arena's own collections (`bumpalo::collections`) so they land in the same
  region. Mixing arena nodes with `std` `Vec` children puts the children back
  on the heap and defeats the purpose.
- **AR-11** (`REVIEW`) Slab allocation recycles fixed-size objects (actor
  state, buffer slots, connection slots) through a free list. A bump arena
  cannot reuse, so it is the wrong tool for a recycled slot; a slab is not a
  general allocator either.
- **AR-12** (`GATE`) Accounting comes from alloc-kit counters or
  `rt-alloc-meter` (`AllocRate`, `LiveSet`), never from a hand count, and a
  `*.budget` file states the cap (MS-4).

### Lifecycle

- **AR-13** (`REVIEW`) One arena per unit of work, never global: per request,
  parse, frame, or pipeline stage. A static or global arena is a finding: it
  is a leak whose lifetime is the process. Reset at the boundary and keep the
  warm chunk (`ds-arena::reset` retains the first chunk).
- **AR-14** (`REVIEW`) No handle escapes: a type borrowing from an arena
  carries a lifetime tied to it, and the arena is declared before its
  handles. Unsafe code that extends the lifetime documents the invariant and
  is reviewed against miri.
- **AR-15** (`REVIEW`) Capacity is declared and enforced. `ds-arena`'s budget
  is hard and `alloc` returns `None` past it; the caller's fallback (grow the
  budget, fail the request, or spill to the heap on a counted path) is
  explicit, never silent.
- **AR-16** (`REVIEW`) `reset` is the only bulk free, and `Drop` does not run
  for arena objects. A type that owns a resource (file, lock, guard) is not
  arena-allocated unless reset-time cleanup is documented and run.
- **AR-17** (`REVIEW`) Alignment is part of the fit. `ds-arena` accepts
  alignment up to 8 (`MAX_ALIGN`, `u64` storage), so a type that needs
  cacheline alignment (`CachePadded`, CL-3) is not allocated from it, or the
  arena honors the alignment. A misaligned pad silently defeats CL-4.

### Hugepages

- **AR-18** (`REVIEW`) An arena chunk of 2 MiB or more gets `MADV_HUGEPAGE`
  per HP-2, and the host state is recorded per HP-8. The page-size half is
  already measured: `shm-rings` `d3212b1` (481x fewer minor faults) and
  `ds-arena` `cf128ab` (30x). An arena over the global allocator that cannot
  advise a chunk it does not own says so per HP-9.

### Verify

- **AR-19** (`MEASURE`) Introducing or resizing an arena ships its
  allocation-count evidence in the same commit: the MS-4 budget's
  `max_allocs` for one unit of work before and after, plus an iai instruction
  count showing no regression (MS-5). An arena that lowers allocations but
  raises instructions is a finding until explained.
- **AR-20** (`MEASURE`) A rejected arena keeps its evidence (MS-11): the
  budget numbers, the instruction count, and the verdict, in docs. "Probably
  slower" is not a rejection.
- **AR-21** (`TEST`) Arena reuse is tested: a test resets and reuses the
  arena, asserting the second unit of work adds no new chunks (warm start)
  and produces the same result. Use-after-reset is caught by the borrow
  checker where possible, and by miri where unsafe is involved.

## Measurement recipe

Run every step on the same host, with the same build, against the same
workload of N units.

1. **Baseline.** With the arena off (or before the change), run the unit of
   work under alloc-kit's tracking allocator and record `total_allocs` and
   `live_bytes`, or run N requests through `rt-alloc-meter`'s `AllocRate`.
   State N and the input generator (MS-13(a)).
2. **After.** The same workload, same N, same counters. The claim is the
   delta, and the `*.budget` records the resulting cap (MS-4).
3. **Instructions.** `iai-callgrind` on the same bench before and after;
   report Ir and the delta against the iai noise floor (0.5%,
   `docs/bench-hub.md`). This is what separates "fewer allocator calls" from
   "faster": an arena can trade allocations for copying.
4. **Page-size arm** (only when a chunk reaches 2 MiB): record the host's THP
   state, the region's `VmFlags` (`hg` advice versus `ht` backing), and the
   minor-fault delta, per the HUGEPAGES-STANDARD recipe.
5. **Report.** Every number carries its command and its host state. A
   number without them is a reading of one configuration, not a property of
   the code.

## Audit rule

There is no script yet; this standard is `declared` in STANDARDS-INDEX. A
deterministic check, when it exists, can only verify that a crate states its
class (AR-1), that a `.budget` file exists next to arena tests (AR-12), and
that an arena-using crate does not declare a process-global arena (AR-13).
Whether the arena actually lowers allocations is measured by the recipe
above, not by a grep.
