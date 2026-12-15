# AS: async runtime overhead discipline

> **Status: PROPOSED (v0.1.0, 2026-12-15).**
> **Version: v0.1.0.** First standard for async task cost: the estate
> spawns tasks and boxes futures in production paths, but had no written
> budget for either.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | T2, T3 (T1 only when it ships a runtime) |
| Oracle | none (declared; measurement recipe in Verify) |

Paths in this document are relative to each sibling checkout under the estate
dev tree unless they name a file in this repository.

## Scope

In scope: every `async fn`, spawned task, boxed future, `select!`, and
`spawn_blocking` call in an estate crate that runs under a runtime.

Out of scope: runtime selection and tuning (worker counts, allocator choice),
executor internals, and `async` used only in tests. This standard is about the
cost and the lifetime of the tasks an estate crate creates.

## The failure this addresses

Three costs are paid per async operation and none of them appear in a
correctness test:

- **Future size.** An `async fn` state machine is as large as its locals
  live across await points. A 64 KiB buffer held across one await makes a
  64 KiB future, and every spawn copies it into the task allocation.
- **Spawn cost.** Every `tokio::spawn` is one allocation plus a scheduler
  enqueue. A spawn inside a loop over subscribers is one allocation per
  subscriber per event.
- **Cancellation.** Dropping a future at an await point runs its
  destructors but does not finish its work. A `select!` loser or an aborted
  task can leave shared state half-updated.

The estate's own precedent has all three shapes:
`eventbus/src/bus.rs:89` spawns one task per async subscriber (`:119` states
it), the same file awaits every handle before returning (`:101-103`), and
`eventbus/src/store/sqlite.rs:5`, `:100` moves rusqlite calls off the
executor with `spawn_blocking`.

## Task classes and size budgets

A crate states its class (AS-1). The defaults below are review triggers, not
proven limits; a measured budget replaces them once the crate has one.

| Class | Default review threshold | Enforcement |
|---|---|---|
| Hot path (T3): per-request or per-event handler | future <= 256 B | size assertion (AS-2) |
| Service (T2): daemon handler, background job | future <= 4 KiB | size assertion (AS-2) |
| Control plane (T1): CLI, setup, admin | no threshold; record the measured size | review |

256 B is four cachelines: the future fits beside the task header in one
allocation. 4 KiB is one page. Exceeding a threshold is not a failure by
itself; it is a question that REQUIREMENTS.md must answer.

## Requirements

Every requirement names its evidence class (MS-3): `GATE`, `TEST`,
`MEASURE`, `REVIEW`.

### Size

- **AS-1** (`REVIEW`) A crate that runs under a runtime declares its class
  and its future-size budget in REQUIREMENTS.md next to its MS-1 tier.
- **AS-2** (`TEST`) A hot-path or service future carries a size assertion:
  build the future, assert `size_of_val(&fut) <= BUDGET`, drop it without
  polling. The test names the budget and the class. It fails on a buffer
  added across an await, which is exactly the regression that is otherwise
  invisible.
- **AS-3** (`REVIEW`) No `Box<dyn Future>` (or `Box::pin` of a hot future)
  on a hot path without a bench showing it pays. Prefer `impl Future`,
  generics, or an enum of concrete futures. A box is one allocation plus an
  indirect call per poll, and both are measurable.
- **AS-4** (`REVIEW`) Large locals do not live across await points. A
  buffer, a decoded frame, or a batch is moved out, boxed deliberately, or
  consumed before the await. The future size in AS-2 is the check.

### Spawn

- **AS-5** (`REVIEW`) No spawn per item in a loop on a hot path. Batch the
  items into one task, or spawn a fixed number of workers that own the
  items. The eventbus precedent is the line: `eventbus/src/bus.rs:89`
  spawns one task per async subscriber, which is acceptable while the
  subscriber count is bounded and publish is not the hot path; a hot
  publish path uses bounded delivery instead (`eventbus/src/bus.rs:94`,
  `eventbus/src/queue.rs:97-114`, one worker draining a queue).
- **AS-6** (`REVIEW`) A spawn is owned or supervised. Owned means the
  handle is awaited or joined in a `JoinSet` before the caller returns, as
  `eventbus/src/bus.rs:101-103` does. Supervised means a daemon owns the
  task and restarts it. A bare `tokio::spawn` whose handle is dropped is a
  finding unless it is a supervised daemon.
- **AS-7** (`REVIEW`) Blocking work never runs on an executor thread: no
  `std::fs`, no blocking socket calls, no long CPU loops. Use
  `spawn_blocking`, as `eventbus/src/store/sqlite.rs:100` does for rusqlite.

### Cancellation and structure

- **AS-8** (`REVIEW`) Every `select!` arm is documented drop-safe with a
  comment on the arm: what is cancelled, what state the drop leaves, and why
  no data or event is lost. An arm is drop-safe when dropping it cannot lose
  a partially completed operation (a read into a caller-owned buffer, a
  half-written frame). An arm that is not drop-safe is wrapped so that it
  is, or moved out of the `select!`.
- **AS-9** (`REVIEW`) Shared state is updated after the last await, or by a
  drop guard. A task aborted between two awaits must not leave a counter,
  queue cursor, or map entry half-updated.
- **AS-10** (`REVIEW`) A library never starts or blocks on a runtime: no
  `Runtime::new`, no `block_on` inside async. The binary owns the runtime;
  `uring-http-kit` and daemons are binaries, kits are libraries.

## Verify

Every async cost claim ships its measurement (MS-3, MS-13):

1. **Future size.** `size_of_val(&fut)` on the built, unpolled future, per
   class. Report the number and the budget. This is `counter`-class
   evidence: deterministic for a given compiler and target.
2. **Per-spawn allocation count.** Run N events under the MS-4 tracking
   allocator (alloc-kit counters, composed by
   `rt-kit/crates/rt-alloc-meter/src/lib.rs:1-14`) and divide allocations
   by events. Report allocations per event before and after. This is
   `counter`-class evidence.
3. **Boxed-future elimination bench.** The same workload with and without
   the box, as a criterion or iai bench. Report it with the MS-13 fields
   (input scale, `black_box`, what it proves, noise floor) and compare
   against bench-hub's floors (criterion 2%, iai 0.5%). This is `feed`-class
   when wall-clock; iai instruction counts are `counter`-class.

A spawn-count claim without the allocation count is an opinion. The count is
cheap: the allocator already counts.

## Audit rule

There is no script yet; this standard is `declared` in STANDARDS-INDEX. The
deterministic check, when it exists, can verify the mechanical half: a
hot-path crate has a size assertion, and a `select!` arm carries a comment.
Whether a spawn is worth its allocation is measured by the recipe above.
