# 0025: pipe-kit — the concurrent data pipeline standard

- **Status**: Accepted
- **Date**: 2026-11-30
- **Deciders**: Wyatt Au
- **Relates to**: docs/ROADMAP.md (Part 6, P-items), ds-kit (SpscRing,
  planned ds-arena), alloc-kit (budgets), ADR-0022 (bench gate)

## Context

Every concurrent pipeline in the estate re-answers the same questions by
hand: how stages hand values off (ad-hoc channels), how backpressure
behaves (unbounded queues that silently balloon, or spin loops), where
allocation happens per message (frequently, per value), and whether the
hot path allocates at all. ds-kit already owns the lock-free ring
(Vyukov, loom-tested); alloc-kit owns allocation budgets; the planned
ds-arena owns region allocation. What does not exist is the composition
layer: the pipeline skeleton a new stage graph inherits instead of
re-inventing.

## Decision

1. **pipe-kit is the estate's concurrent pipeline kit**, L1: it may
   depend on L0 leaves (ds-kit, alloc-kit, algo-kit) and nothing else.
2. **Handoffs compose ds-kit's rings.** pipe-kit does not re-implement
   lock-free queues; every channel is ds-ring (or a documented wrapper
   over it). Async stages get waker-based blocking on top of the
   lock-free primitives, never a second queue implementation.
3. **Async without an executor mandate**: pipe-kit's async surface uses
   raw waker plumbing (core::task) so it works under any runtime
   (tokio, smol, embedded executors). The kit never spawns, never
   selects a runtime.
4. **Arenas for message lifetimes**: pipeline payloads that borrow come
   from a region arena (ds-kit's ds-arena when it lands; until then a
   pipe-kit-local bump arena behind the same contract). The budget
   story stays alloc-kit's: a pipeline declares its allocation budget
   in `*.budget` form like everything else.
5. **Backpressure is bounded, always.** Every handoff has a capacity;
   unbounded queues are prohibited in pipe-kit APIs. Slow-stage
   behavior is a documented contract per primitive (yield, drop-oldest,
   or block), never silent growth.
6. **Proof ladder as everywhere**: loom for the waker plumbing,
   proptest for stage composition, iai for handoff counters. A
   pipeline that allocates per message fails its own budget test.

## Consequences

- New stage graphs inherit bounded handoffs and budget enforcement by
  construction; the "unbounded Vec queue between threads" pattern dies.
- Async pipelines remain runtime-portable (raw wakers), at the cost
  that pipe-kit owns a small amount of waker plumbing that loom must
  model.
- ds-arena landing in ds-kit removes pipe-kit's temporary local arena.
