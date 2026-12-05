# Rigor and Measurement Audit: Kit Repos (2026-12-05)

Sweep C of the 2026-12-05 estate audit. Scope: the 12 kit repos (algo-kit, ds-kit, type-kit, alloc-kit, enc-kit, math-kit, pipe-kit, hash-kit, num-kit, test-kit, bench-kit, text-kit) plus engineering-standards, plus a seeded spot-check of 10 random registered Rust support repos. Evidence is ONLINE (GitHub Actions state via `gh run list --limit 1` and the run's jobs list) plus LOCAL (dev tree, checked out at each repo's default branch on 2026-12-05).

Method per kit repo: (1) CI workflow pins and inputs read from `.github/workflows/ci.yml`; (2) latest default-branch run conclusion from the Actions API; (3) rigor artifacts counted in the local tree (`benches/` dirs, `*.budget` files, `verify.rs` with `#[cfg(kani)]`, `REQUIREMENTS.md`, `supply-chain/` vet store, and `git ls-files` hygiene); (4) coverage job conclusion extracted from the latest run's jobs; (5) layering via `scripts/check-layers.py --cwd <repo>` against `estate-tiers.json`; (6) dependency currency via `cargo update --dry-run` (count of `Updating` lines, networked, threshold: more than 25 packages means stale); (7) workspace graph via `cargo tree --workspace --offline` (cargo rejects cycles, exit 0 means acyclic).

## Kit scorecard

Shared facts: all 12 kits pin `rust-kit.yml@2ec741bd77ac1fb669d12783bdcd5bdae45dee23` with `tier: a` and `all-features: true`; every kit has a `supply-chain/` vet store; no kit tracks `target/` or `.cargo/config.toml` in git; `cargo tree` exits clean in all 12 workspaces; all layer checks pass; `cargo update --dry-run` would change at most 4 packages per repo (threshold 25).

`budgets` cell: kits hold zero `*.budget` files by design. alloc-kit is the M-5/M-6 mechanism (`parse_budget_file`, `load_budget_file`, tracking allocator, exercised by `crates/alloc-kit/tests/budgets.rs` and `tests/tracking.rs`); budget files live consumer-side (one file: `estate-integration/tests/primitive_kits.budget`). Counted green with this footnote.

| repo | CI | kani | bench | budgets | coverage | vet | verify.rs | REQUIREMENTS | layers | deps-currency |
|---|---|---|---|---|---|---|---|---|---|---|
| algo-kit | ✓ | ✓ job | ✓ 4 dirs | n/a consumer-side | ✓ | ✓ | ✓ 4 files | ✓ 4 | ✓ | ✓ 1 update |
| ds-kit | ✓ | ✓ job | ✓ 3 dirs | n/a consumer-side | ✓ | ✓ | ✓ 3 files | ✓ 3 | ✓ | ✓ 3 updates |
| type-kit | ✓ | ✓ job | ✓ 1 dir | n/a consumer-side | ✓ | ✓ | ✓ 1 file | ✓ 1 | ✓ | ✓ 1 update |
| alloc-kit | ✓ | ✓ job | ✗ 0 dirs | ✓ mechanism | ✓ | ✓ | ✓ 1 file | ✓ 1 | ✓ | ✓ 1 update |
| enc-kit | ✓ | ✓ job | ✓ 2 dirs | n/a consumer-side | ✓ | ✓ | ✓ 2 files | ✓ 2 | ✓ | ✓ 1 update |
| math-kit | ✓ | ✓ job | ✓ 2 dirs | n/a consumer-side | ✓ | ✓ | ✓ 2 files | ✓ 2 | ✓ | ✓ 1 update |
| pipe-kit | ✗ failure | ✓ job | ✓ 2 dirs | n/a consumer-side | ✗ failure | ✓ | ✓ 2 files | ✓ 2 | ✓ | ✓ 4 updates |
| hash-kit | ✓ | ✓ job | ✓ 2 dirs | n/a consumer-side | ✓ | ✓ | ✓ 2 files | ✓ 2 | ✓ | ✓ 1 update |
| num-kit | ✓ | ✓ job | ✓ 1 dir | n/a consumer-side | ✓ | ✓ | ✓ 1 file | ✓ 1 | ✓ | ✓ 1 update |
| test-kit | ✓ | ✗ absent | ✓ 1 dir | n/a consumer-side | ✓ | ✓ | ✗ absent | ✗ absent | ✓ | ✓ 1 update |
| bench-kit | ✓ | ✗ absent | ✓ 1 dir | n/a consumer-side | ✓ | ✓ | ✗ absent | ✗ absent | ✓ | ✓ 1 update |
| text-kit | ✓ | ✓ job | ✓ 1 dir | n/a consumer-side | ✓ | ✓ | ✓ 1 file | ✓ 1 | ✓ | ✓ 1 update |

Score: 111 of 120 cells green, 9 red. `budgets` cells are green by the consumer-side convention above; without that convention the budget column is 0 files in all 12 kits (one finding, noted below).

Kani pins: the 10 kani jobs use `model-checking/kani-github-action@69d357bade1eb7b32bc3fc3d5c3d173c5bfa5237` with `kani-version: "0.67.0"`, matching the version the local `REQUIREMENTS.md` evidence was produced with.

Coverage: the `quality / coverage` sub-job of the latest run is green in 11 kits; pipe-kit's is red (same root cause as its CI failure).

## Spot-check: 10 random registered support repos

Sample: every registered `support` repo with published crates and a local tree (88 candidates), seeded random 10 (seed 20261205). type-kit appears in both tables because it is registered support; the row is repeated for sample fidelity.

| repo | latest workflow | conclusion | layers | tracked hygiene | cfg(kani) |
|---|---|---|---|---|---|
| accessctl | nightly-soak | ✓ | ✓ | clean | 0 files |
| actor-kit | sim-sweep | ✓ | ✓ | clean | 0 files |
| cal-model | vet-reconcile | ✓ | ✓ | clean | 0 files |
| docs-proof | CI | ✓ | ✓ | clean | 0 files |
| leptos-map-search | bitrot | ✓ | ✓ | clean | 0 files |
| leptos-stale-indicator | bitrot | ✓ | ✓ | clean | 0 files |
| money (decimal-money) | mutation | ✓ | ✓ | clean | 0 files |
| sheet-core | CI | ✓ | ✓ | clean | 0 files |
| type-kit | CI | ✓ | ✓ | clean | 1 file |
| uds-kit | bitrot | ✓ | ✓ | clean | 0 files |

All 10 green. Tracked hygiene (no `target/`, no committed `.cargo/config.toml`) holds in all 10; the 2026-11-16 accessctl CARGO_TARGET_DIR incident has not regressed.

## Findings

Red cells and audit observations, most severe first.

1. **pipe-kit main is red since commit f0372ce (2026-12-04).** "chore: untrack target/ build artifacts; add .gitignore" also added a new `pipe-mpmc` crate (326-line `lib.rs`, 109-line test, new `Cargo.toml`) in the same commit, and that code fails the quality matrix: `fmt --check` (verified locally: diff in `crates/pipe-mpmc/src/lib.rs:149`), `clippy (deny warnings)`, `check`, `test`, `vet`, and the coverage threshold. The previous commit (5ab47de, kani alignment) was green. Fix: format `pipe-mpmc` and clear the vet/coverage findings, or split the chore from the crate addition.
2. **engineering-standards `docs / doc-gates` is red on main (2026-12-05).** `doc-lint: FAIL (tier k)`: an em dash is present in docs, plus markdownlint MD012 in `docs/adoption-2026-12-04.md:334` and MD004/MD032 in `docs/algo-survey-2026-12-04.md:93,119`. Pre-existing red, unrelated to this report's file; noted because it gates every push on main until fixed.
3. **alloc-kit enables `iai: true` with zero bench targets.** `crates/alloc-kit/Cargo.toml` declares `iai-callgrind.workspace = true` as a dev-dependency, but the repo has no `benches/` directory and no `[[bench]]` section, so the iai counter gate (ADR-0022) has nothing to measure. Either add the intended bench targets or drop the input and dep until they exist.
4. **test-kit and bench-kit have no kani job, no `verify.rs`, no `REQUIREMENTS.md`.** This deviates from the kit pattern (type-kit/text-kit/enc-kit reference shape: kani job plus per-crate `#[cfg(kani)]` harnesses plus proof-ladder `REQUIREMENTS.md`). Defensible for L0 utility kits, but it is a deliberate gap that should be recorded as such (or closed) rather than drifted into.
5. **Pin drift: all 12 kits pin `rust-kit.yml@2ec741bd`, two workflow revisions behind HEAD.** Commits 4899522 (budgets gate input, bench-runner label, redundancy sweep, M-5/M-6/M-14/M-2 CI side) and 352d87d (kani input, O-1) landed after the pin, so no kit can pass `budgets:` or use `kani-args:`/`bench-runner:` until repinned. Benign today (nothing red depends on it), but it means the M-5/M-6 CI gate exists upstream and is wired to zero kits.
6. **Budget file inventory.** Exactly one `*.budget` file exists in the audited tree: `estate-integration/tests/primitive_kits.budget`. alloc-kit ships the parsing and enforcement mechanism with tests, but no kit repo carries its own budget file. Consistent with consumer-side measurement; flagged so the M-5/M-6 rollout status is explicit.

## Layering verdict (estate-wide, audited slice)

22 of 22 repos pass the layer check (12 kits plus 10 spot-checked support repos). The 12 kits declare zero estate dependencies (all leaf crates at L0 per `estate-tiers.json`), so upward-tier violations and estate layer cycles are impossible by construction in this slice; workspace graphs are acyclic (`cargo tree --workspace --offline` exit 0 in all 12).

## Dependency currency verdict

No outliers. Pending `cargo update --dry-run` changes per kit: algo-kit 1, ds-kit 3, type-kit 1, alloc-kit 1, enc-kit 1, math-kit 1, pipe-kit 4, hash-kit 1, num-kit 1, test-kit 1, bench-kit 1, text-kit 1. All far below the stale threshold of more than 25 packages. Cargo.lock mtimes range 2026-11-29 to 2026-12-05.
