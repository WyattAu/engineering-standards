# OMNI-CORE: the Omni template contract
> **Status: CURRENT (v1.0.0, 2026-12-27).** Living document; changes via ADR (SM-7).

Every repo in the [Omni template family](https://github.com/WyattAu?tab=repositories&q=omni-template)
(R, LaTeX, C++, Flutter, Python, Rust, TS, Go, Haskell, Embedded, Infra,
Dotfiles) ships these invariants. Derived projects inherit them; template
changes that violate one require an ADR in the template repo.

Two canons extend these invariants without adding a thirteenth:
[`STANDARDS-MODEL.md`](STANDARDS-MODEL.md) says how a concern becomes a
standard and what evidence class it must carry, and
[`DESIGN.md`](DESIGN.md) is the visual and interaction canon
(DS-1..DS-19, numbers and rationale, gated by
`scripts/check-design-tokens.py`). [`STANDARDS-INDEX.md`](STANDARDS-INDEX.md)
records which concerns are standardized and how widely each gate is adopted.
Changes to either canon require an ADR, like any other change here.

## The 12 invariants

| # | Invariant | Why |
|---|---|---|
| 1 | **Scripts are canonical; CI is a mirror.** `scripts/*` do the work; CI runs exactly those scripts. No CI-only steps. | "pipeline is the contract"; local green ⇒ CI green |
| 2 | **Thin `Makefile` wrapper** over scripts with the same verbs everywhere (`build test bench lint fmt fmt-check coverage contract ci`). | muscle memory across languages |
| 3 | **Monorepo-first**: `packages/*` / `crates/*` / cabal project / go.work; always with a demo **internal-dependency pair**. | repo = unit of consistency, package = unit of reuse |
| 4 | **Nix flake devShell** = system-dependency source of truth; the language-native lockfile owns language deps. direnv `.envrc`. | one toolchain pin shared by host/CI/containers |
| 5 | **Two devcontainer flavors**: image-based default + `.devcontainer/nix/` (nix+direnv → flake shell). Both built in CI. | user choice; neither rots |
| 6 | **pre-commit mirrors CI gates**; same formatters/linters, same failures. | hook failures are rehearsal, not surprise |
| 7 | **CI shape**: push(main)+PR + **monthly bitrot cron** + one **experimental allowed-fail leg** (next toolchain version) + concurrency cancel. | catches ecosystem drift; never blocks on tomorrow |
| 8 | **GitHub housekeeping**: dependabot (lang + actions, Mon, grouped), CODEOWNERS, issue templates, PR template, SECURITY.md, `.editorconfig`, `.gitattributes`. | hygiene is not per-repo taste |
| 9 | **Docs**: ARCHITECTURE.md (why) + README (how) + CONTRIBUTING + ADR dir + REQUIREMENTS.md + THREAT-MODEL.md for untrusted-input parsers. | decisions are dated, not re-litigated |
| 10 | **Security defaults**: explicit least-privilege `permissions:` per workflow, gitleaks + typos hooks, artifact attestation on releases, secret-redaction conventions. | templates ship safe by default |
| 11j | **Runner hardening** (step-security/harden-runner; zizmor cache-poisoning): tag-triggered release workflows run harden-runner (audit egress first, block after review) as their first step, and never enable build caches -- caches outlive the run and a poisoned one reaches every later run including releases. | release paths are poison-resistant |
| 11i | **Agent-facing interfaces** (agents.md standard; llms.txt; loop 25 gate): AGENTS.md is the single contract; CLAUDE.md is a pointer (`@AGENTS.md`), never a fork; llms.txt is the LLM projection, gated against placeholders. New agent vendors get a pointer projection, not a second contract. | every agent reads the same contract |
| 11h | **SBOM & dependency review** (CycloneDX; Syft; GH dependency review): PRs fail on newly added HIGH-vulnerability dependencies and on strong-copyleft licenses; releases ship a CycloneDX SBOM artifact; VEX statements are a filed follow-up requiring honest triage. | consumers can map advisories to themselves |
| 11g | **Trunk discipline** (GitHub merge queue; bors lineage): main is validated as a *grouped future state* via the merge queue, FIFO on green -- not as N independently-green PRs that go stale on landing. CI triggers on `merge_group`; protection rules target `main` exactly (no wildcards); the admin bypass used by automation is a recorded deviation, not a hidden one. | main is never stale relative to its checks |
| 11f | **Formal verification** (Lean kernel; mathlib CI practice): machine-checked properties live where the language supports them, and CI audits them -- `#print axioms` printed per theorem, any `sorry` fails the build, documented behavior is proven not just described. Non-formal gates are strong but empirical; the distinction is stated, not blurred. | specs that cannot rot |
| 11e | **Flaky-test policy** (Google Testing Blog; Mill; nextest): failed tests retry once, and the retry is reported as flake data -- blanket retries are masking. Test isolation is preferred over retrying (nextest per-test processes in the Rust kit; pytest-randomly order randomization in the Python kit). Quarantine = non-blocking + owner + ticket + 14-day expiry + written exit criteria; it never deletes or silently skips. | trustworthy CI signal |
| 11d | **Update policy** (RB report 2026-03; 2026 TeamPCP/axios campaigns): package releases age before automated adoption -- 30d majors, 7d minors, 7d github-actions, 3d patches; Dependabot security PRs bypass the cooldown by design. Lockfiles stay committed so build-time resolution is always cold. | takedown-window-resistant dependency adoption |
| 11c | **Provenance** (SLSA; Sigstore/in-toto): every *distributable* artifact gets build provenance bound to the publishing workflow's OIDC identity -- GH artifact attestations for files we ship, registry-generated provenance where the registry does it (npm --provenance, PyPI PEP 740). Repos with no distributable artifacts say so instead of claiming coverage. Publishers stay unarmed by default (fresh templates skip, not fail). | non-falsifiable provenance per artifact |
| 11b | **Reproducibility** (Lamb & Zacchiroli, IEEE Software 2022): a build is reproducible when *all legitimate inputs*; toolchain versions, epoch, locale, lockfiles, runner environment; are recorded per run (`.buildinfo`) and replicated, not merely the command. Gate = double-build artifact-hash compare + input-record comparison. Python-family artifacts additionally forbid bytecode caches (`*.pyc`, `__pycache__`): a deterministic poisoned `.pyc` passes hash comparison (RB report 2026-03). Toolchains that embed timestamps by design run in report mode with the mismatch explained (ADR-0006). | reproducible, diagnosable, poisoning-resistant artifacts |
| 11 | **Release**: CHANGELOG + tag; per-language publisher with provenance/attestation (release-plz / uv+trusted publishing / changesets / goreleaser / attested binaries). | reproducible, attributable artifacts |
| 12 | **Forgejo adapter**: thin `.forgejo/workflows/*.yml` calling the same scripts. | self-hosted mirroring stays cheap because scripts are canonical |

## Persisted state: the estate data envelope

Every file a component writes as durable runtime state uses the estate
data envelope (`{"fmt":"estate.data","ver":N,"kind":"<crate>.<purpose>",
"updated_at":RFC3339,"data":{…}}`) with atomic writes, deterministic
serialization, kind validation on load, and loud state loss. Normative
rules and the reference implementation (clawdius-core `datafmt`):
[docs/data-envelope.md](docs/data-envelope.md). New state files without
the envelope are review blockers.

## Release profile canon

Cargo build profiles are canon, not per-repo taste. The Rust template's
`[workspace] Cargo.toml` (and therefore every derived repo) declares:

| Profile | Keys | Why |
|---|---|---|
| `[profile.release]` | `lto = "thin"`, `codegen-units = 1`, `strip = true` | the required trio |
| `[profile.dev]` | `opt-level = 1` | faster iteration; debuginfo and debug assertions stay on |
| `[profile.bench]` | `debug = true` | optimized benches still profile |

Lib-only crates are exempt: a library publishes no profile of its own;
the consumer's profile applies. Security-posture overrides are permitted
when stated -- `overflow-checks = true` in release (keymoat) is the
recorded example. Deriving repos may tighten, never silently diverge.

## Measurement: every crate, every applicable parameter

Every crate declares its blast-radius tier and satisfies the measurement
ladder for that tier: benches that actually run, evidence classes per
claim (counter / recorded / law / feed), allocation budgets, instruction
counts, percentile budgets for hot paths, size caps for shipped binaries,
the applicable observability laws, an oracle for every optimized kernel,
generated (never hand-copied) numbers, and evidence for rejected
optimizations. Normative rules MS-1..MS-12 and the tier matrix:
[docs/MEASUREMENT-STANDARD.md](docs/MEASUREMENT-STANDARD.md). The
capability catalog is [docs/catalog/observability-quant-catalog.md](docs/catalog/observability-quant-catalog.md).
A crate whose measurement items are neither satisfied nor declared N/A
with a reason is a review blocker.

## Coverage tiers (informational defaults)

| Language | a | b | c |
|---|---|---|---|
| Rust (llvm-cov) | ≥90% | ≥80% | ≥70% |
| Python (pytest-cov) | ≥90% | ≥80% | ≥70% |
| Go (go test -cover) | ≥80% | ≥70% | ≥60% |
| Haskell (hpc) | ≥70% | ≥60% | ≥50% |
| C/C++ embedded | host tests + flash/RAM **size budgets** instead | | |

## Template naming

- `Omni{Lang}-template`; the scaffold (`OmniRust`, `OmniTS`, `OmniGo`, …;
  `OmniR` is taken by R).
- `Omni{Lang}-{variant}`; derivatives (`OmniLaTeX-CV`, `OmniCPP-docker`).
- Topics: `omni-template` + language + `template` (+ `monorepo`, `nix`,
  `devcontainer` where they apply). Every Omni is a **GitHub template repo**.
- License: **Apache-2.0** for all templates (commercial use expressly
  permitted). Estate crates keep their own licensing.

## Template vs estate

`apply-standards.sh` (and per-language variants) remain the idempotent way
to re-apply estate templates to *any* derived repo. Omni repos ship the
files pre-baked; both paths must produce the same result.
