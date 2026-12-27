# Version map (informative)

> Informative annex, not a standard (SM-1: each row's rule lives in its
> canon; this map only routes). Motivation: the vat-rules/double-entry
> 0.1.1 graph-split cascades showed versioning decisions scattered across
> eight homes; this table answers "which versioning rule applies to this
> artifact" in one screen.

| Artifact | Versioning rule | Normative home |
|---|---|---|
| Crate API | semver; 0.x experimental; 1.0 at three consumers; breaks only in majors | `docs/API-STANDARD.md` (AP-1..AP-6); oracle `cargo-semver-checks` in `scripts/release-gate.py` |
| Dependency adoption | 30d majors / 7d minors / 7d actions / 3d patches; security PRs bypass | OMNI-CORE 11d; `docs/DEPENDENCY-COOLDOWN.md` (CD-1..3) |
| Dependency versions in manifests | carets, one major per family, no dual-version shims | `docs/DEPS-STANDARD.md` (DS-1..6) |
| Payload schema (estate.data) | `ver` bumps on breaking change; loaders reject newer, migrate older | `docs/data-envelope.md` rule 3 |
| Wire frames and protocols | version field in-frame; golden vectors regenerate diff-clean | `specs/wire-kit.md` (§Semantics, §Requirements) |
| Endpoint paths | `/v1` from first breaking change; majors as `/v2` with sunset | `docs/ENDPOINTS-STANDARD.md` (EN-5) |
| Standards (this corpus) | header version; material change = bump + ADR + changelog | `STANDARDS-MODEL.md` (SM-7); `standards/standards.yml` ranges (STANDARDS-CORE §5) |
| Specs and docs | DRAFT/REVIEW/CURRENT/FROZEN/SUPERSEDED stamps with versions | SPEC-CORE §5 |
| Toolchain | MSRV gate per repo | `scripts/check-msrv.py` |
| Release artifacts | CHANGELOG + tag + provenance/attestation | OMNI-CORE 11, 11b, 11c |
