# ADR-0059: ohlcv-kit: the validated bridge between the fixed-point and measurement OHLCV lanes

- **Status**: Accepted (2026-12-31): operator instruction, centralization implementation session; pilot of docs/composition-template.md
- **Date**: 2026-12-31
- **Deciders**: Wyatt Au (operator instruction, 2026-12-31 session)
- **Relates to**: ADR-0040 (consumer gate), docs/layers.md, docs/composition-template.md, ADR-0024 (one canonical encoding kit), tape-kit D-01 (no floats on the money path)

## Context

The estate stores OHLCV prices in two lanes: `tape-kit` holds
`i64` at fixed-point scale 1e8 (the money-path lane, D-01 - no floats),
`bar-store-kit` holds `f64` rows inside estate.data envelopes (the
measurement lane). Each kit validates its own rows; nothing owned the
conversion between them, which is where precision loss silently
breeds. The skygauge kit-mapping doc routed the lane by hand; the
estate-first search (kit catalog + dev tree) found no crate owning the
cross-lane conversion - the gap this composite closes.

## Decision

| Field | Value |
|---|---|
| Ingredient kits | tape-kit 0.1 (`std`), bar-store-kit 0.4 (crates.io), conformance-kit 0.1 (dev-dependency, fixture oracle) |
| Resulting contract | `to_candle` (nearest, error <= 0.5 scaled unit, sub-scale prices refused - never silently zeroed), `to_candle_exact` (canonicity: the f64 must be the nearest value of its money-lane integer; float dust refused), `round_trip` (identity by verification), `cadence` (Interval -> Timeframe), `to_tape` (whole-series monotonic + OHLC gate) |
| Declared layer | L2: domain composition, no IO. Tiered deps today: bar-store-kit L0; tape-kit and conformance-kit are not yet tiered (registration debt, tracked by the estate-wide layer gate advisories). L2 satisfies the ceiling rule against every tiered dep and leaves room for the ingredients' registrations. |
| Refusals | No storage (append/read stays in bar-store-kit), no ingest (fetch-kit's plane), no analytics/indicator math (analytics-kit), no market-calendar logic beyond tape-kit's `detect_gaps(ignore_weekends)` flag. A composite that absorbs everything is a god-crate. |
| Non-duplication | estate-first search performed (kit catalog + dev tree): both ingredients validate their own rows; no crate owned the cross-lane conversion (the skygauge kit-mapping doc routed the lane by hand - the gap this kit closes) |

### What "exact" means (recorded so it is not re-derived wrong)

The naive exactness criterion - "the f64 is a multiple of 2^-k that
also clears the 5^8 in 1e8" - collapses to multiples of 1/256 and
would refuse every honest decimal price. The meaningful criterion is
**canonicity**: all integers under 2^53 are exact in `f64`, and
multiplication rounds to nearest, so `d * 1e8` snaps to an integer for
any honest decimal. A price therefore crosses exactly when
`round(d*1e8)/1e8` reproduces `d` - honest decimals pass, float dust
(the `0.1 + 0.2` class) is refused. Both gates bound magnitudes at
4.5e15 scaled units (under 2^52) so the `<= 0.5` bound and the
canonicity check hold without exception. Two test iterations and one
wrong analysis went into this paragraph; it is cheaper to read it than
to repeat them.

## First consumer (ADR-0040 gate - mechanical)

| Field | Value |
|---|---|
| Consumer repo | skygauge (`sg-score`) |
| The dependency edge | `crates/sg-score/Cargo.toml`: `ohlcv-kit = "0.1"`, used by the price-series storage lane (`storage_lane` module) |
| Landing loop | 2026-12-31 session (this one): publish 0.1.2 and the consumer edge land in the same loop |

## Consequences

- Ceiling rule verified: `estate-tiers.json` entry `ohlcv-kit: L2`;
  estate-registries layer gate green.
- Consumer dependency edge landed in the same loop (skygauge
  `sg-score`, `storage_lane` module with tests).
- Contract oracle green: `ohlcv.conversion.v1` golden fixture via
  conformance-kit; 13/13 tests; clippy pedantic clean.
- No ingredient API forked: ohlcv-kit calls `Bar::new`, `Candle::new`,
  `Tape::new`, `Tape::detect_gaps`; it copies nothing. Facade
  re-exports keep consumers on one dependency.
