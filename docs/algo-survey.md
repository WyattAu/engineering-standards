# A0 algorithm redundancy survey

Status: complete 2026-11-29 · Method: grep over 244 local clones with
confirmation reads (±10-15 lines) on every hit; vendored code and forks'
C-port expectations excluded · Feeds: ROADMAP.md Part 2 (A1 seeds), Part 3
(ds-kit), M-14 (redundancy sweep). All file:line pointers measured that day.

## Verdict

Redundancy is real, measured, and partly *caused by policy*: L1 crates copy
algorithms out of `percentile-kit` (L2) because layering forbids upward
dependencies (clock-kit/src/ring.rs:12 states this in its header). The fix is
structural: canonical algorithm crates at L0/L1 leaf position (algo-kit,
type-kit, ds-kit), not more copying.

## Measured duplicate counts by class

| Class | Repos with real implementations | Anchor evidence |
|-------|--------------------------------|-----------------|
| Percentile/nearest-rank | 8-9 (clock-kit, flag-kit, CivitForge x4 in-repo, aether-core, crawlkit-scanner, aileron-maint, plychart, EvergreenShims) | clock-kit/src/ring.rs:12 documents copying because L1 cannot depend on L2 percentile-kit |
| Money/decimal math outside `money` | 4-5 (invoice-kit, clawdius x3, trade-tester) | invoice-kit/src/lib.rs:167 hand-rolls a full i128+scale Decimal |
| Hand-rolled PRNGs | 6 (plychart, fresco + fresco-phase3, accessctl, vane, ferro, latent-oracle-data) | fresco/crates/fx/src/rand.rs:25 and fresco-phase3's are byte-identical |
| Fixed-capacity sample rings | 4 (+shm-rings cross-process) | clock-kit LatencyRing, omni-tick segments, vane/crates/vane-kernel/src/spsc.rs:19, percentile-kit tracker |
| Binary search loops | 4 (os-core omni-tick, trade-tester, sqlite-btree, pgrust-fork) | os-core/crates/omni-tick/src/lib.rs:316 re-writes `partition_point` |
| Hash functions | 3 non-fork (1brc-rust, ferro GearHash, latent-oracle-data splitmix-Zobrist) | 1brc-rust/src/main/rust/WyattAu/src/main.rs:45 |
| Binary codecs (SBE family) | 5 (wire-kit, omni-sbe, mp4-core, id3-core, sqlite-btree) | wire-kit/src/sbe/mod.rs:1 |
| SIMD kernels | 2, both known (simd-tokenizer, omni-sbe) | os-core/crates/omni-sbe/src/simd.rs:22 |
| Sorting (non-std) | 1, fork-justified (pgrust-fork tuplesort) | pgrust-fork tuplesort/src/radix.rs |
| FFT bit-reversal | 1 (dsp-core, justified) | dsp-core/src/fft.rs:198 |

## Numerical risk finding (urgent, independent of redundancy)

Zero compensated summation anywhere in the estate. plychart accumulates GARCH
log-likelihood (volatility.rs:113) and Pearson r (stats.rs) in naive f64
folds, and duplicates Gaussian-elimination-with-pivoting 4x in one repo
(svi.rs:103, cointegration.rs:114, factor.rs:179, stats.rs:129). algo-accum
(A1, merged) exists to close exactly this; migration is P1 after A1 lands.

## Whole-repo duplication (M-14 sweep input, not algo-kit scope)

- clawdius / clawdius-driver / clawdius-maint: usage.rs, billing.rs,
  invoice.rs are byte-identical across all three (diff-verified).
- fresco vs fresco-phase3: fx/src/rand.rs and phys-kit/particles.rs
  byte-identical; phase3 is a snapshot fork, every algo fix lands twice.

## Surprises

- invoice-kit's doc comment cites three production incidents as justification
  for its own Decimal while the estate already owns `money` (billing-kit
  re-exports it): a same-estate fork of the exact concern `money` owns.
- omni-ring is absent from the local tree today (registered crate, no
  checkout); shared-state turned out to be counters/TTL/gates, not a ring.
  The assumed known-trio ring overlap is thinner than expected; the measured
  ring duplication is clock-kit / omni-tick / vane / percentile-kit.
- SQLite-btree search loops are justified (page-resident layout);
  pgrust-fork ports are justified (upstream algorithm parity). Do not absorb.

## Absorb/retire matrix (A1 seed decisions)

| Candidate crate | Absorbs (measured duplicates) | Retires |
|-----------------|-------------------------------|---------|
| algo-accum (done) | naive f64 folds behind GARCH/Pearson/percentile paths | the "zero compensated summation" finding |
| algo-search | omni-tick partition_point rewrite; trade-tester tick search | hand-rolled binary search outside fork/btree-justified repos |
| algo-rng | fresco x2, plychart, accessctl, vane, latent-oracle-data, ferro LCG | every hand-rolled PRNG; fresco-phase3 whole-file duplicate |
| algo-stream (A2) | the 8-9 percentile copies; percentile-kit becomes the L2 domain front over an L1 leaf | the copy-because-of-layering pattern |
| ds-ring (A2, Part 3) | clock-kit LatencyRing, omni-tick segments, vane SpscRing | 4x eviction-cursor machinery; shm-rings stays for cross-process |
| type-fixed (A2, Part 3) | invoice-kit Decimal, clawdius cents x3 | money keeps domain semantics over an L1 fixed-point primitive |
