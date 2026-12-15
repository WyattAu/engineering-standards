# HP: hugepages and transparent hugepage policy

> **Status: PROPOSED (v0.1.0, 2026-12-15).**
> **Version: v0.1.0.** First standard for page-size policy: the estate
> already maps long-lived rings and arenas, but had no written rule for
> which mapping gets huge pages and which deliberately does not.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | T2, T3 (T1 only when it maps shared memory) |
| Oracle | none (declared; measurement recipe in Verify) |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every long-lived mapping, arena, ring, or buffer pool owned by an
estate crate: shared-memory rings, arena chunks, registered io_uring buffers,
and any allocation that stays mapped for the process lifetime or is touched by
a latency-sensitive thread.

Out of scope: kernel page-reclaim policy, page-cache tuning for ordinary file
I/O, allocator internals, and hugepage reservation on hosts (an operations
concern, noted in HP-5). This standard decides **per mapping**, not per host.

## The failure this addresses

A 2 MiB region backed by 4 KiB pages needs 512 TLB entries; the same region
behind one huge page needs one. A core's L2 dTLB holds roughly one to two
thousand entries, so a few hundred MiB of ring and arena traffic evicts the
translation for everything else and every access past the TLB pays a page walk.
The cost is invisible in tests: the program is correct, only slower and
noisier.

The estate already owns the mappings this applies to, with no page-size
policy attached:

| Precedent | What it maps |
|---|---|
| `shm-rings/src/ring.rs:140`, `:181`, `:309` | `MmapMut` over a caller-supplied file (`ring.rs:290-295` opens it; `MAP_SHARED`) |
| `ds-kit/crates/ds-arena/src/lib.rs:58`, `:72` | arena chunks default to 4 KiB, allocated as `Vec<u64>` through the global allocator |
| `uring-kit/src/buffer.rs:40-49`, `src/lib.rs:13-17` | registered buffer slots, kernel-pinned for the ring's lifetime |

Three different backing stories (file mapping, heap chunks, pinned slots) is
why the rule is a class table: the right answer is not the same for each.

## Workload classes

The class decides the policy. A crate states its class (HP-1), and the class
picks the row:

| Class | THP policy | Why |
|---|---|---|
| Long-lived arena or ring backing, region >= 2 MiB | `madvise` mode plus `MADV_HUGEPAGE` on the region | dTLB coverage is the whole point; the region is touched for the process lifetime |
| Latency-jitter-sensitive daemon | `MADV_NOHUGEPAGE` on the general heap; `MADV_HUGEPAGE` only on named large regions | khugepaged and direct compaction can stall a faulting thread for milliseconds |
| Registered or pinned buffers | explicit hugepages preferred; THP plus `MADV_HUGEPAGE` as fallback | fewer pages to pin and fewer TLB entries to walk for the ring's lifetime |
| Short-lived allocation, or total region < 2 MiB | not applicable | a 4 KiB page is already the right granularity; advice costs a syscall and changes nothing |

## Requirements

Every requirement names its evidence class (MS-3): `GATE`, `TEST`,
`MEASURE`, `REVIEW`.

### Classify and advise

- **HP-1** (`REVIEW`) A crate that owns a long-lived mapping states its
  workload class in REQUIREMENTS.md next to its MS-1 tier. No class, no
  page-size claim.
- **HP-2** (`REVIEW`) A mapping that is at least 2 MiB and lives for the
  process lifetime gets `MADV_HUGEPAGE`. The code names the region, its size,
  and why it qualifies. Precedent target: the shm-rings mapping
  (`shm-rings/src/ring.rs:309`) and any uring-kit buffer pool large enough to
  cross 2 MiB (`uring-kit/src/buffer.rs:40-49`).
- **HP-3** (`REVIEW`) Estate code never depends on the host running
  `transparent_hugepage/enabled=always`. The code asks per mapping with
  `madvise`; a host policy of `madvise` is the documented deployment default.
  In `never` mode the advice is a no-op, and the crate must still be correct.
- **HP-4** (`REVIEW`) A latency-sensitive daemon sets `MADV_NOHUGEPAGE` on
  the general-purpose heap (or runs with THP `never`) unless a measurement
  shows a win. The opt-in is per named region, never process-wide. Rationale:
  a fault that triggers direct compaction is a tail-latency event, and the
  heap is the region where it is least predictable.
- **HP-5** (`REVIEW`) Explicit hugepages (`MAP_HUGETLB`, hugetlbfs) are used
  only when the size is known up front and the mapping is shared or pinned:
  shm rings and registered buffer arenas qualify. Reservation
  (`vm.nr_hugepages`) is an operations setting, so the code has a documented
  fallback to THP plus `MADV_HUGEPAGE` when no huge pages are reserved. It
  never fails startup because the host was not pre-configured.
- **HP-6** (`REVIEW`) For file-backed rings, the backing filesystem is part
  of the decision: anonymous THP applies to anonymous memory and shmem/tmpfs,
  not to a regular-file page cache, so `shm-rings` gets THP only when its
  caller-supplied path is on tmpfs, and gets huge pages on a regular file only
  through hugetlbfs. The caller documents which one it chose
  (`shm-rings/src/ring.rs:290-295`).

### Background behaviour

- **HP-7** (`REVIEW`) khugepaged is not a latency mechanism. Code never
  relies on background collapse for a deadline; it advises the region it
  owns. Any measurement that involves THP records the host's `enabled`,
  `defrag`, and khugepaged state, because `defrag=always` can turn a fault
  into a synchronous compaction.

### Verify

- **HP-8** (`MEASURE`) A hugepage change ships the before/after recipe below
  in the same commit. The recipe has three readings, and all three are
  reported: `VmFlags`, the minor-fault delta, and TLB mpki.
- **HP-9** (`REVIEW`) "Not applicable" is an allowed answer and is written
  down with its reason: the region is smaller than 2 MiB, or it is
  short-lived. `ds-arena`'s default 4 KiB chunk
  (`ds-kit/crates/ds-arena/src/lib.rs:58`) is not applicable by size, and an
  arena over the global allocator cannot advise a chunk it does not own.
- **HP-10** (`REVIEW`) Hugepage policy is per mapping, not per crate: one
  crate may run `MADV_NOHUGEPAGE` on its heap and `MADV_HUGEPAGE` on its ring.
  A crate-wide statement that hides that split is a finding.

## Measurement recipe

Run all four steps on the same host, pinned to one core, with the workload's
normal concurrency.

1. **Host state (record it, never assume it).**
   `cat /sys/kernel/mm/transparent_hugepage/enabled` and `.../defrag`; note
   whether khugepaged is running.
2. **VmFlags and backing.** For the process, find the mapping in
   `/proc/<pid>/smaps` (by path for a ring, by address range for an arena) and
   read `KernelPageSize`, `AnonHugePages`, and `VmFlags`. `hg` means
   `MADV_HUGEPAGE` was advised; `ht` means the range is actually backed by a
   huge page. `hg` without `ht` is advice that did not take, and that is a
   finding, not a pass.
3. **Minor-fault delta.** Read `minflt` from `/proc/<pid>/stat` before and
   after first-touch of N MiB. With 4 KiB pages the delta is about N/4 KiB;
   with 2 MiB pages it is about N/2 MiB. This proves the fault amortization
   separately from the TLB effect.
4. **TLB mpki.** Use rt-perf's data-TLB counters and its MPKI helper
   (`rt-kit/crates/rt-perf/src/lib.rs:788-816`: `dtlb_misses()`, `mpki()`),
   or the equivalent `perf stat -e dTLB-load-misses,dTLB-store-misses,instructions`
   and compute misses per kilo-instruction as `misses / instructions * 1000`.
   Report before and after; a change that does not move mpki has not been
   shown to work.

A number without the host state from step 1 is not evidence. It is a reading
of one configuration presented as a property of the code.

## Audit rule

There is no script yet; this standard is `declared` in STANDARDS-INDEX. The
deterministic check, when it exists, can only verify that a crate that maps
more than 2 MiB carries a stated class and an `madvise` call site. Whether the
advice is the right one is measured by the recipe above, not by a grep.
