# 0024: One canonical encoding kit (enc-kit)

- **Status**: Accepted
- **Date**: 2026-11-29
- **Deciders**: Wyatt Au
- **Relates to**: docs/algo-survey.md (Binary codecs row: 5 SBE-family
  implementations), docs/ROADMAP.md (Part 4, E-items), wire-kit `sbe` module,
  os-core `omni-sbe`

## Context

The estate hand-rolls the same wire primitives in every crate that touches
bytes: wire-kit's `sbe::Endianness` carries checked `u16/u32/u64/i64` reads
and writes in both byte orders; omni-sbe re-derives the same logic inside its
ladder; mp4-core, id3-core, and sqlite-btree each carry their own
format-parity readers (justified forks of external formats). The A0 survey
measured the SBE family at five implementations and named the absorb
direction. Below the format forks sits a shared layer nobody owns: checked
fixed-width primitive access over untrusted buffers, plus the FIX SBE frame
vocabulary (8-byte header, repeating-group dimensions, varData prefix) that
both wire-kit and omni-sbe implement separately, with drift already visible
(only wire-kit supports big-endian schemas; only omni-sbe is `no_std`).

Every new encoder/decoder today starts by copying one of these, so the
duplication grows with each market-data surface.

## Decision

1. **enc-kit is the estate's canonical encoding kit**, an L0 leaf (zero
   estate dependencies, like algo-kit/ds-kit/type-kit): any tier may depend
   on it. Two crates:
   - `enc-fixed`: checked fixed-width primitive reads/writes over raw
     buffers, both endiannesses, `no_std`, no panics, hostile-buffer
     posture (every out-of-bounds access is `Option`/`Result`).
   - `enc-sbe`: the FIX SBE frame vocabulary (header, groups, varData)
     built on `enc-fixed`, byte-order explicit per call. FIX SBE is
     adopted as the estate wire base because two implementations already
     speak it; the estate standardizes on the industry format rather than
     inventing a third one.
2. **Prohibited surface**: new hand-rolled `*_at`/`*_bytes` byte-slice
   primitives in estate crates. Format-parity forks (mp4, id3, btree) are
   exempt: they implement external standards byte-for-byte.
3. **Consumers migrate, not fork**: wire-kit's `sbe` module moves its
   primitive layer onto `enc-fixed` (keeping its public API); omni-sbe
   adopts `enc-sbe`'s header/group decode for its portable ladder. SIMD
   kernels stay put: they are performance surfaces over the same
   contract, not competing encoders.
4. **The standard is spec'd**: enc-kit ships SPEC.md with numbered
   normative sections (byte order, bounds behavior, extension rules) so
   iteration happens by amending the spec under ADR, not by editing
   implementations in place.
5. Proof ladder as in the other kits: forever-oracle, proptest
   differential tests, iai-gated benches; loom only if lock-free members
   appear.

## Consequences

- Wire-format bugs get fixed once: a bounds or byte-order defect in the
  primitive layer patches in enc-kit and every consumer inherits it.
- wire-kit and omni-sbe shrink (the primitive layer leaves both);
  omni-sbe gains big-endian support via the shared layer if it needs it.
- mp4/id3/btree stay as-is (external format parity), recorded in the
  survey as justified.
- New encoding surfaces (log formats, capture files, IPC frames) start
  from enc-sbe or a sibling enc crate, not from a copy of either
  existing implementation.

## Amended same day, after measuring the consumers (2026-11-29)

Decision 3's migration claims did not survive measurement:

1. **wire-kit is mandate-locked.** Its manifest declares "L1 substrate:
   zero estate-internal dependencies by mandate (edge-format leaf)" with
   a no-runtime-dependencies section. Migrating its primitive layer onto
   enc-fixed would break a recorded design constraint. E-3 therefore
   changes from "migrate" to an owner decision: keep the edge-format
   independence (mandate stands; wire-kit is exempt from decision 2's
   prohibition) or relax the mandate in a new ADR. Not done silently.
2. **omni-sbe has no frame decode to absorb yet.** Its v0.1.1 scope is
   the price-ladder extraction kernel (validate-once, mask-multiply
   lanes, AVX2 twin) plus format constants; the header/group decode does
   not exist. Its ladder is a performance surface over the same
   contract, so decision 3's performance-surface exemption applies
   as-is. The absorb direction is forward: when omni-sbe grows its
   header decode (pillar VI/K6), it builds on enc-sbe instead of
   deriving a third copy.

Original decision 3 text is kept above unmodified; this amendment
records what measurement actually supports.
