# Workflow: strategy-adjacent math (the MATH-SPEC ladder)

Applies to any code where correctness is the product: pricing math,
fixed-point money arithmetic, solver cores, consensus rules. Source of
truth: the trade-tester / amm-core split (E-06, 2026-12-10), which
shipped this ladder as a working system — 856,830-swap differential
conformance, Lean THM-1..9, and a public crate split with zero
strategy leakage.

## The ladder (spec → proof → execution)

1. **Spec first.** Theorems are stated in the spec BEFORE they are
   proved or implemented. `MATH-SPEC.md` carries REQ-* and THM-* with
   confidentiality marking (public-safe vs PRIVATE).
2. **Proof in Lean 4 + Mathlib.** Every THM gets a machine-checked
   counterpart or an explicit spec decision deferring it. `lake build`
   is the final gate. Zero sorries.
3. **Execution cites the REQ.** Implementation comments reference the
   REQ-AMM they satisfy (clock-kit style). The crate tests mirror the
   theorems as property tests.

## The differential testbed (the acceptance gate)

The pattern that makes this ladder trustworthy:

- Record reference outputs from the real system (on-chain swaps, a
  published library, a validated dataset).
- Replay N real cases through your implementation.
- Require **bit-exact** (or documented-tolerance) conformance and
  report the percentage. amm-core M0: 856,830 live swaps at 100.000%;
  the residual 0.00093% exotic class was triaged, not averaged away.

Rules:

1. Conformance percentage is reported, never implied.
2. Mismatches are triaged into named failure classes (flash/donation,
   ±wei boundary rounding), each with a spec decision.
3. The testbed is opt-in (`TEST_RPC_URL`) so CI stays hermetic — but
   its green is NOT proof the replay ran. See the trap below.

## Traps (learned 2026-12)

- **std test prelude hides no_std breakage.** Tests compile with the
  std prelude; the crates.io tarball verify builds DEFAULT features.
  Missing `alloc` imports and float intrinsics (`sqrt`/`ln`/`powf`)
  surface only there. Fix: `libm` + a std/native dispatch helper
  (analytics-kit), and publish dry-runs as a gate.
- **create-tree rejects EMPTY tree arrays** when provisioning gh-pages
  via the Git Data API — build the blob first, then a tree WITH
  entries (tape-kit landing provisioning).
- **ICMP-only "down" probes misreport.** Probe a port (SSH/PVE UI).
  2026-12-11: hosting01 was reported down all day while up.

## Numeric representation policy (N-01 summary)

- Prices: i64 fixed-point, scale documented in the format metadata
  (tape-kit: 1e8). No floats in storage.
- Returns/ratios: f64 with documented tolerance in fixtures.
- Conversion happens ONCE at the ingest boundary; internal code never
  re-parses floats into the store.
- Exactness: decimal inputs with ≤8 decimals convert exactly to the
  1e8 scale for values < 9e10 (checked at ingest).

## Checklists

**Before publishing a strategy-adjacent crate:**
- [ ] MATH-SPEC or equivalent normative doc, confidentiality marked
- [ ] REQ-cited public functions
- [ ] Differential testbed wired (opt-in), conformance % reported
- [ ] Property tests for overflow/rounding/monotonicity in CI
- [ ] Leakage scan: no strategy material, no endpoints, no internal
      names in the public tree
- [ ] no_std verify: `cargo publish --dry-run` with default features

**Before trusting a "green" CI run on quant code:**
- [ ] The differential testbed ran (not skipped — skipped jobs report
      success in Forgejo when the runner queue is saturated)
- [ ] Conformance percentage from the latest replay is attached to the
      release notes
