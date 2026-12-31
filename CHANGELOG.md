# Changelog

One version for the document set, not for a package: this repository ships
standards, gates and token documents, so the unit of release is the canon.
Material change means version bump + ADR + entry here
(`STANDARDS-MODEL.md` SM-7, SPEC-CORE §5, AGENTS.md rule 6). A version bump
lands in the header of every document that changed.

## 0.10.3 - 2026-12-31

- `.github/workflows/{rust-kit,release-kit,attest,deps-health}.yml`: every
  SHA-pinned `dtolnay/rust-toolchain` step now declares `toolchain:` (
  21 steps; `stable` where the comment says stable, existing `nightly`
  legs already explicit). A SHA pin discards the action's ref-as-selector
  rule, so the step silently used the `toolchain` input default of
  whichever branch the pinned SHA came from - webauthn-kit's fuzz-smoke
  lost its `@nightly-2026-12-15` this way and floated onto a nightly that
  cannot compile locked asn1-rs 0.7.2 (E0308, fixed there in dc0a399).
  `scripts/check-pin-consistency.py` now fails any SHA-pinned dtolnay
  step without the explicit input, so the next sweep cannot regress.
  `kit-v1` may move to this release per ADR-0031 (backwards compatible:
  same effective selector); moving the tag is an operator step.

## 0.10.2 - 2026-12-19

- `.github/workflows/rust-kit.yml`: targets and components now reach the
  rustup install (dtolnay/rust-toolchain) instead of Swatinem/rust-cache,
  which declares no such inputs and silently ignored them. Fixes the wasm
  legs (wasm32-unknown-unknown, wasm32-wasip1), the embedded leg
  (thumbv7em-none-eabihf) and the miri leg (nightly + the miri
  component). Evidence: validkit hit E0463 (can't find crate `core`) on
  the embedded target and "cargo-miri not installed" on the miri target
  (triage 2026-12-19). `kit-v1` moves to this release per ADR-0031:
  backwards compatible, same jobs and input names. Consumers can drop
  repo-local workarounds once their kit pin carries this release.

## 0.10.1 - 2026-12-13

- `.github/workflows/rust-kit.yml`: two new optional inputs, so `kit-v1`
  moves to this release per ADR-0031 (backwards compatible for every
  caller): `bench-ingest` (bool, default false: ingest criterion/iai
  results into bench-hub and compare against the parent commit) and
  `extra-apt` (string, default "": extra system packages for the
  inherited jobs, appended to the apt install lines). The iai summary
  transform moved from an inline awk into bench-hub's `iai-summary`.

## 0.10.0 - 2026-12-12

- `CI-CORE.md` (C1..C7, PROPOSED): estate CI/CD contract per the
  2026-12-12 audit (345 repos, 1,437 workflow files, 339 dirty:
  590 HIGH / 1,819 MED): kit consumption, kit pin tags, permissions
  floor, time hygiene, sprawl rules, CI-of-CI.
- `scripts/ci-audit.py` (+ self-test, PASS; PyYAML): offline CI-CORE
  machine check, full estate in 8.3 s; `--repo/--strict/--json`.
- `.github/workflows/rust-kit.yml`: `ci-audit` advisory job scanning the
  caller's workflow files (LOOP.md graduation after one loop).
- ADR-0030 `docs/adr/0030-ci-core-contract.md` (Proposed); kit release
  channel via `kit-v<major>` tags.
- `STANDARDS-INDEX.md`: CI/CD contract row added (`advisory`); totals
  61 concerns, 48 machine-checked, 14 advisory.
- C6 (standard-bearer complies): `Makefile` with the OMNI verb set
  (build/test/lint/fmt/fmt-check/coverage/contract/ci, each sequencing
  canonical scripts); `.github/actions/setup-rust` composite consumed
  9x in rust-kit.yml (dtolnay 15->6, Swatinem 10->1, dual-toolchain
  features-matrix inline with justification); ADR-0023 restructured to
  pass check-adr (Decision alias + Consequences, text preserved);
  agents-projections em-dash sweep (gen-agents-md titles already clean;
  265 -> 0 in the projection tree).

## 0.9.0 - 2026-11-10

- tier-route.py: OMNI CI-tier router (traits + language -> tier, coverage floor, tooling; estate-tiers.json layer lookup), per context-standards routing-contract.

- `PROVENANCE.md` (PV-1..PV-3, PROPOSED): build provenance contract per
  OMNI-CORE 11c; requires an attestation workflow (using
  `actions/attest-build-provenance` with `id-token`/`attestations` write)
  or an explicit `.provenance-scope` declaring `distributable: none`.
- `scripts/check-provenance.py` (+ self-test, 9 fixtures, PASS):
  per-repo stdlib gate (`--path`, `--json`). This repo conforms via
  `.github/workflows/attest.yml`.
- ADR-0021 `docs/adr/0021-provenance-is-gated.md` (Proposed);
  `estate-audit.yml` runs the check as advisory for one loop
  (AGENTS.md rule 3).
- `STANDARDS-INDEX.md`: provenance and attestation moved
  `declared` -> `advisory`. Totals 45 machine-checked, 31 gated,
  11 advisory, 8 declared.

## 0.8.0 - 2026-11-10

- ADR-0020 graduated: dependency adoption cooldown
  (`DEPENDENCY-COOLDOWN.md` / `check-dependabot-cooldown.py`, CD-1..CD-3,
  OMNI-CORE 11d) moved `advisory` -> `gated` after a clean loop (CI
  42758017750, cfa334c, standards-index green). Totals 45
  machine-checked, 31 gated, 10 advisory, 9 declared.
- `estate.yml`: registered `docs-search` (public, Rust, Apache-2.0,
  docs/support, measured 2026-11-10 via gh api) to clear the audit error
  "repo is missing from estate.yml" seen on 42758017750/42758240703.

## 0.7.0 - 2026-11-09

- `DEPENDENCY-COOLDOWN.md` (CD-1..CD-3, PROPOSED): Dependabot update
  cooldown contract per OMNI-CORE 11d (github-actions >= 7d default;
  other ecosystems >= 30/7/3d semver or default >= 30).
- `scripts/check-dependabot-cooldown.py` (+ self-test, 12 fixtures,
  PASS): per-repo stdlib gate (`--path`, `--json`) for dependabot.yml.
- ADR-0020 `docs/adr/0020-dependency-cooldown-is-gated.md` (Proposed);
  `estate-audit.yml` runs the check as advisory for one loop
  (AGENTS.md rule 3). This repo conforms (`.github/dependabot.yml`).
- `STANDARDS-INDEX.md`: dependency adoption cooldown moved
  `declared` -> `advisory`. Totals 45 machine-checked, 30 gated,
  11 advisory, 9 declared.

## 0.6.0 - 2026-11-09

- ADR-0019 graduated: repo hygiene (`REPO-HYGIENE.md` / `check-hygiene.py`,
  RH-1..RH-4, OMNI-CORE 8) moved `advisory` -> `gated` for CODEOWNERS,
  SECURITY.md, and issue/PR templates after clean loops (CI 42725718935,
  42728537738). Totals 44 machine-checked, 30 gated, 10 advisory.

## 0.5.0 - 2026-11-09

- ADR-0018 graduated: ADR practice (`DECISIONS.md` / `check-adr.py`,
  DC-1..DC-8) moved `advisory` -> `gated` in `STANDARDS-INDEX.md` after
  one clean loop (CI 42725718935, 577a49d). Adoption measured at 18
  records, 0 findings. Totals 44 machine-checked, 27 gated, 13 advisory.

## 0.4.0 - 2026-11-09

- `REPO-HYGIENE.md` (RH-1..RH-4, PROPOSED): vulnerability reporting path
  (SECURITY.md), CODEOWNERS ownership rules, issue templates, and pull
  request templates; implements OMNI-CORE 8.
- `scripts/check-hygiene.py` (+ `scripts/test-check-hygiene.py`, 10
  fixtures, PASS): per-repo presence/shape gate, stdlib-only, `--path`.
- ADR-0019 `docs/adr/0019-repo-hygiene-is-gated.md` (Proposed);
  `estate-audit.yml` runs the self-test and check as advisory for one loop
  (AGENTS.md rule 3).
- Reference templates added (`templates/CODEOWNERS`,
  `templates/PULL_REQUEST_TEMPLATE.md`, `templates/ISSUE_TEMPLATE/*`) and
  this repo adopts root `SECURITY.md`, `.github/CODEOWNERS`,
  `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/*`.
- `STANDARDS-INDEX.md`: CODEOWNERS, SECURITY.md, and issue/PR templates
  moved `declared` -> `advisory` (REPO-HYGIENE.md / `check-hygiene.py`).
  Totals 44 machine-checked, 14 advisory, 10 declared.

## 0.3.0 (2026-11-09)

### Added

- `DECISIONS.md` (DC-1..DC-8), the ADR practice standard: numbered, stable
  filenames; machine-readable status and ISO date; required context,
  decision and consequence sections; amendment over silent rewrite (ADR-0018).
- `scripts/check-adr.py`, which gates the mechanical subset and accepts the
  three metadata forms already present in the corpus, plus
  `scripts/test-check-adr.py` (9 fixtures). Measured against this repository:
  16 records, 0 findings, 1 reported sequence gap (`0007` absent).
- CI runs the ADR gate as an advisory `standards-index` step (one loop).

## 0.2.0 (2026-11-09)

### Changed

- `DESIGN.md` DS-10, DS-11 and DS-12 move from `SHOULD` + `REVIEW` to `MUST`
  with a gate (ADR-0017). The type scale, spacing scale and motion set are
  now token groups with closed constraints rather than review checklists:
  integer px on one ratio, 4 px multiples starting at the base, durations
  inside named bands, and a mandatory 0 ms reduced-motion path.

### Added

- `type`, `space` and `motion` groups in both reference documents, measured
  by the gate: 5 type steps at ratio 1.25, 8 spacing steps from 4 to 64, and
  durations plus three cubic-bezier easings.
- `check-design-tokens.py` gains `type-*`, `space-*` and `motion-*` rules and
  the `--require-scales` flag that makes the three groups mandatory; CI
  passes it for both documents.
- 11 new fixtures in `test-check-design-tokens.py` (18 total), one per rule
  family, so a rule that stops firing fails the gate's own self-test.
- `CHANGELOG.md`, which SM-7 required but which did not exist.

## 0.1.0 (2026-11-09)

### Added

- `STANDARDS-MODEL.md` (SM-1..SM-11): how a standard is written, evidenced,
  versioned and indexed.
- `DESIGN.md` (DS-1..DS-19) and the reference palette, with the twelve-role
  closed vocabulary and ten gated contrast pairs per variant.
- `COMMITS.md` (CS-1..CS-9) and the measured commit-history baseline.
- `ADOPTION.md` (AD-1..AD-9) and `candidates.yml`, the third-party decision
  registry with API-measured metadata.
- `STANDARDS-INDEX.md`: 57 concerns, each with its standard, requirement ids,
  gate, enforcement level and measured adoption.
- Gates and self-tests: `check-design-tokens.py`, `check-commits.py`,
  `check-standards-index.py`, `check-adoption.py`, `audit-repo-settings.py`,
  `buildinfo.sh`.
- `tokens/estate-dark.dtcg.json` and `tokens/estate-light.dtcg.json`.
