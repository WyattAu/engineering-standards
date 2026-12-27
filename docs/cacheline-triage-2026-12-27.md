# Cache-line triage plan (2026-12-27)

> Informative plan, not a standard. `CACHELINE-STANDARD.md` (CL-1..CL-12)
> owns the rules; this document turns its 2561-finding advisory pile into a
> gate without teaching the estate to ignore it.

## Verdict

Gating all 2561 findings today would fail every kit at once, which trains
bypass. The sequence is triage, declared suppression, then a delta gate:
new violations fail, old ones carry SM-6 exceptions with owner and expiry.

## Fresh sample (2026-12-27, `check-cacheline-discipline.py --root`)

| Repo | Findings | Notes |
|---|---|---|
| metrics-kit | 0 (18 files) | clean |
| shm-rings | 10 (CL-A) | `RingHeader`/`RingHeaderV2`: adjacent atomics without `CachePadded<T>` (`src/header.rs:78-96`, `:273-277`, `loom_ring.rs:48`) |
| executor-kit | 7 (CL-A) | same class |

The estate-wide figure (2561 findings across 845 files in 66 checkouts,
2026-12-14) stands as the full-tree baseline; the sample above shows the
hot spots are the ring/executor headers, exactly the lock-free structures
CL targets.

## Procedure

1. **Triage the hot spots** (one loop each): shm-rings, executor-kit, then
   the top sites from a full-tree run. A finding is either fixed (wrap in
   `CachePadded<T>`, per CL-3) or justified (the fields are read-mostly, or
   the struct is written once at init: CL-4/CL-7 comment).
2. **Declare the residue**: findings that will not be fixed carry a
   suppression with owner, reason, and expiry (SM-6; no silent waivers).
3. **Flip the gate to delta mode**: after the hot spots are clean, the
   checker runs per changed file in CI; a new CL-A/B/C fails the build.
   The estate-wide count is re-measured quarterly (MEASURE).
4. **Hardware constants**: the 64-byte line constant moves into `hw-kit`
   (checkout exists at `~/dev/src/github.com/WyattAu/hw-kit/`) so CL and AS
   standards cite one constant instead of literals; queued for the hw-kit
   owner, not this repo.
5. **Dynamic half stays a named gap** (`perf c2c`, ADR-0028) until a soak
   harness exists; no promises.
