# Packaging standard (PK-1..PK-8)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: provenance adoption 6/125 and SBOM 1/125
> (`STANDARDS-INDEX.md`, 2026-11-09); the release profile canon (OMNI-CORE);
> REUSE 3.3 gated estate-wide; the key-permissions finding fixed in
> `22cd0de` (check-secrets-hygiene).

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | K (published crates) |
| Oracle | `scripts/release-gate.py` |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| PK-1 | A crate publishes only through `scripts/release-gate.py` (build, test, clippy, fmt, pins, semver). | TEST | one door, so one place to refuse |
| PK-2 | The `.crate` carries source, manifests, README, and license files; tests, fixtures, and CI config stay out (`include`/`exclude` reviewed at first publish). | REVIEW | every shipped byte is a promise someone maintains |
| PK-3 | `[package.metadata.layers]` ships in the package so consumers can read the crate's layer without the repo. | GATE (check-layers.py) | the layer claim is part of the artifact |
| PK-4 | License files and REUSE 3.3 compliance are gating before publish. | GATE (tool:reuse) | already estate law; restated as a packaging step |
| PK-5 | Releases carry build provenance bound to the publishing workflow identity (OMNI-CORE 11c). | GATE (planned; advisory now) | consumers verify what they import |
| PK-6 | Releases ship a CycloneDX SBOM artifact (OMNI-CORE 11h). | GATE (planned; advisory now) | advisories must map to consumers |
| PK-7 | Yank is a recorded decision (incident class `infra`, IR-5), never a semver-mistake cleanup; broken releases get a patch, not a yank. | REVIEW | yanking breaks downstream builds silently |
| PK-8 | `cargo package --list` is reviewed when the package exceeds 1 MB; generated code and vendored blobs need a stated reason. | MEASURE | bloated crates cost every consumer's build |

## Adopting

PK-1 and PK-3..4 are already true of the release path; PK-5..6 ride the
existing advisory rows until they gate. The index row tracks adoption over
the next publish wave.
