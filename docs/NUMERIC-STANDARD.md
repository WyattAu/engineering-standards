# Numeric standard (NS-1..NS-27)

Status: adopted 2026-12-13 · quant program WS-B package N-01 (`docs/ROADMAP-QUANT.md:58`)
· exemplar: trade-tester `docs/MATH-SPEC.md` · gates: N-02 golden fixtures, N-03 property
tests · index row: `STANDARDS-INDEX.md`.

The rule this standard encodes: **every numeric value that crosses a crate boundary declares
three things: its representation (unit, scale, width), its rounding policy, and its overflow
policy.** A value that declares none of them is a defect even when today's answer is right.

## Scope

In scope: every number produced or consumed by an estate crate: prices, amounts, balances,
returns, AMM reserve math, timestamps, ratios, percentiles, indices, and counts.

Out of scope:

- Display formatting (thousands separators, currency symbols) and chart axes.
- `f64` in telemetry and plotting, which the MATH-SPEC permits explicitly
  (`trade-tester docs/MATH-SPEC.md:59-60`), under one condition: a telemetry float never
  flows back into a decision or a stored money value.
- Statistical model selection (which estimator to use). This standard governs how the
  chosen number is represented, rounded, overflow-checked, and compared.

Estate law it operationalizes: "fixed-point or checked arithmetic on money-paths; no silent
overflow" (`docs/ROADMAP-QUANT.md:54`).

## Representation per domain

| Domain | Representation | Rounding | Overflow | Adopted from |
|---|---|---|---|---|
| Prices, amounts, balances, fees | integer minor units at an explicit scale. Fixed-point is `Fixed<SCALE>`: raw `i128` meaning `raw / 10^SCALE` | explicit `Round` argument on every lossy operation, no global default | checked `i128`; unrepresentable results return `None`, never wrap | type-fixed `src/lib.rs:1-12`; double-entry `README.md:41` |
| Returns, yields, ratios consumed by statistics | `f64` with a documented tolerance per function | none (tolerance replaces rounding) | non-finite rejected at the boundary | `trade-tester docs/MATH-SPEC.md:59-60`; trade-tester decision-log D-250 |
| AMM swap math | `u256` bit-exact, 512-bit intermediates for products | floor for amount-out; floor then `+1` for amount-in | `None` models an on-chain revert; no wrap | `trade-tester docs/MATH-SPEC.md:40-42`, `:87-96`, `:112-116` |
| Timestamps, durations | integer Unix seconds or milliseconds at a declared unit; RFC3339 only at the `estate.data` envelope boundary | truncation to the declared unit only at the boundary | checked | `docs/data-envelope.md:14` |
| Ratios and percentiles used by gates | nearest-rank over sorted samples: `ceil(q * n)` clamped to `[1, n]`, the rank-th sample returned, never interpolated | none | rank index clamped, sample values untouched | percentile-kit `src/quantile.rs:7-11`; `docs/MEASUREMENT-STANDARD.md:34` |
| Indices, counts, lengths | `usize`; market index levels are the price domain | n/a | checked, with kani on the index math | `docs/quant-workshop-handbook.md:34` |

- **NS-1** Scale is part of the type or the name. A bare integer amount with no scale in its
  type, field name, or doc comment is a review finding.
- **NS-2** One value has one scale. Conversion between scales is a single explicit step with
  a test, never an inline `* 100` or `/ 1e8`.
- **NS-3** Money never becomes a float, not even transiently: `Amount` is "an exact integer
  at an explicit scale; no float anywhere" (double-entry `README.md:41`).
- **NS-4** Mixed currencies or scales are refused, not converted: "An entry cannot balance
  across currencies without inventing a rate" (double-entry `README.md:30`).
- **NS-5** A timestamp carries its unit in the type or name, and values of different units
  are never compared.
- **NS-6** A percentile read states its estimator. The estate gate convention is
  nearest-rank (percentile-kit `src/quantile.rs:7-11`); an interpolated variant must say so
  at the call site.
- **NS-7** `f64` is legal for returns and statistics and illegal for money and AMM execution
  (`trade-tester docs/MATH-SPEC.md:59-60`, `:87-88`).
- **NS-8** A numeric field names its unit in the type or the field name. `[f64; N]` with a
  doc comment "price" is acceptable; `[f64; N]` with no unit is not.

## Overflow policy

| Context | Legal | Forbidden |
|---|---|---|
| Money paths: balances, postings, fees, prices | checked add/sub/mul/div returning `Option`/`Result`; widened intermediates where the product needs them | `wrapping_*`, `saturating_*`, unchecked `as` casts |
| AMM execution | `FullMath.mulDiv` semantics: 512-bit intermediate, floor division, `None` on `d = 0` or quotient overflow (`trade-tester docs/MATH-SPEC.md:89-92`) | any float; any wrap |
| Measured values that feed decisions | checked, or a documented saturating op with a test that pins the clamp | silent wrap |
| Telemetry, display, budgets | saturating or clamping at the presentation edge is legal | clamping inside the measurement |
| Indices and counts | checked math with explicit bounds | unchecked slice indexing |

- **NS-9** Overflow on a money path is checked and reported, never wrapped: "Overflow and
  unrepresentable results return `Option::None` and never wrap" (type-fixed
  `src/lib.rs:9-11`).
- **NS-10** An `as` cast in money-path code is legal only when the preceding check proves
  the range, and that check carries a test or a kani harness.
- **NS-11** Saturating arithmetic is legal only at the presentation or budget edge. A
  saturated value never flows back into a decision, a stored balance, or a signal.
- **NS-12** `debug_assert` is not an overflow policy: release behavior must be defined,
  documented, and tested.
- **NS-13** The AMM domain is the one place a 512-bit intermediate is mandatory rather than
  optional (`trade-tester docs/MATH-SPEC.md:89-92`, REQ-AMM-002).

## Rounding policy

| Domain | Mode | Why | Source |
|---|---|---|---|
| AMM amount out | floor | protocol semantics, bit-exact | `trade-tester docs/MATH-SPEC.md:40-42` |
| AMM amount in (exact output) | floor, then `+1` | conservative: guarantees the requested output is delivered | `trade-tester docs/MATH-SPEC.md:112-116` |
| Ledger posting | caller-named mode, no default | the authorities disagree: IEEE 754 and ISO 80000-1 default half-even, ZATCA mandates half-up | double-entry `README.md:45-57` |
| Fixed-point mul/div | `Round::Floor`, `Round::Ceil`, or `Round::HalfEven`, passed per call | one policy core, visible at the call site | type-fixed `src/lib.rs:45-57` |
| Percentiles | none (rank selection) | interpolation would invent samples | percentile-kit `src/quantile.rs:7-11` |
| `f64` statistics | none | rounding is not observable at `f64` precision; use tolerance | `trade-tester docs/MATH-SPEC.md:59-60` |
| Timestamps | truncate to the declared unit at the boundary only | mixed units are the bug class | `docs/data-envelope.md:14` |

- **NS-14** Every lossy money operation takes its rounding mode as an argument. A helper
  that chooses a mode internally is a finding (type-fixed `src/lib.rs:1-12`).
- **NS-15** Round once, at the boundary that owns the value. Successive rounding is refused:
  ISO 2 §3.3 and GB/T 8170-2008 §3.3.1 forbid `97.46 -> 97.5 -> 98` (double-entry
  `README.md:54-57`).
- **NS-16** Sub-minor amounts are refused at the ledger boundary, not rounded away silently:
  "The rounding belongs at the boundary that produced the number" (double-entry
  `README.md:31`).
- **NS-17** `HalfEven` is the default for neutral statistics and general money math.
  `HalfUp` is used where a filing authority mandates it (ZATCA E-Invoicing vF §10,
  double-entry `README.md:50`). `Floor` is used only where a protocol defines it (AMM).
- **NS-18** A rounding change is a behavior change: it follows the gate in NS-26.

## Tolerance policy (`f64`)

- **NS-19** `==` on `f64` is legal only for bit-identical replay of the same computation, or
  for classifying special values. Otherwise compare approximately.
- **NS-20** Approximate comparisons use the combined form `|a - b| <= atol + rtol * |b|`,
  with `atol` and `rtol` named constants declared next to the function and documented in its
  doc comment. One pair per function, never one global epsilon.
- **NS-21** A tolerance is justified by the precision of the inputs, not fitted to the
  observed error of the implementation. A measured tolerance cites the measurement that set
  it.
- **NS-22** Absolute-only tolerance is forbidden at large magnitudes; relative-only tolerance
  is forbidden near zero. That is why the combined form is the default.
- **NS-23** Non-finite inputs are rejected at the boundary, and NaN is never compared: the
  tolerant-reader guard precedent is typed, bool-rejecting, and finite-guarded (trade-tester
  decision-log D-250).
- **NS-24** A tolerance states what it discriminates. The trade-tester parity check is the
  measured lesson: a 1e-3 slope tolerance without an exact-`n` assert false-alarmed every
  afternoon once the tape window slid (trade-tester decision-log D-383, D-385). Exact
  invariants stay exact asserts; only genuinely approximate quantities get tolerance.
- **NS-25** Tightening or loosening a tolerance is a behavior change: it follows the gate in
  NS-26.

## No silent behavior change

- **NS-26** A change to representation, scale, rounding mode, tolerance, overflow behavior,
  or formula is a contract change. It lands only with: (1) a pinning test that encodes the
  old documented behavior, (2) a test for the new behavior, (3) an owner decision recorded
  in the commit or the decision log, and (4) the change named in the commit message and in
  the document that owns the number.

The D1 precedent (`docs/ROADMAP-2026.md:236-238`): "a pinning test per documented behavior,
contract changes decided by the owner, never refactored silently". The pricing audit found
that the proration chain cancels algebraically: Annual charges the FULL list price (the
advertised "2 months free" never survives the math) and Monthly truncates 2900 to 2892. The
behavior was pinned by tests (clawdius 6ad724c) and the pricing-contract decision was filed
for the owner instead of being refactored (`docs/ROADMAP-2026.md:272`).

The numeric analogue is MATH-SPEC D1 (`trade-tester docs/MATH-SPEC.md:46-50`): the
real-valued model chooses trade sizes and the integer model executes them, bound together
by differential testing at >= 99% conformance over >= 1M swaps (`:97-106`). A change to
either model requires re-validating the other against that gate.

- **NS-27** A numeric diff with no test delta is a review blocker. A fixture regenerated
  from the implementation under test is not a pinning test: it encodes the new behavior and
  calls it expected.

## Review checklist

| # | Check | Pass | Finding |
|---|---|---|---|
| NS-R1 | Representation declared | unit and scale in type, name, or doc | bare `i64` amount |
| NS-R2 | Rounding named | lossy ops take the mode | helper rounds internally |
| NS-R3 | Overflow checked | `Option`/`Result` on money paths | `wrapping_`/`saturating_` reachable from a money path |
| NS-R4 | Casts proven | `as` guarded by a checked range | unchecked `as` |
| NS-R5 | `f64` comparison documented | `atol`/`rtol` named and justified | `==` or a bare epsilon literal |
| NS-R6 | Non-finite handled | rejected at boundary, `is_nan` used | NaN reaches a decision |
| NS-R7 | Integer fixtures exact | bit-exact assertion on integer domains | approximate assertion on `u256` |
| NS-R8 | Scale conversion explicit | one step with a test | inline `* 100` / `/ 1e8` |
| NS-R9 | Behavior change gated | pinning test + owner decision | numeric diff with no test delta |
| NS-R10 | Estimator stated | percentile or aggregate names its definition | interpolated vs nearest-rank unstated |
| NS-R11 | Timestamp unit declared | unit in type or name | seconds compared to milliseconds |
| NS-R12 | Tolerance justified | cites input precision or measurement | tolerance fitted to current output |
