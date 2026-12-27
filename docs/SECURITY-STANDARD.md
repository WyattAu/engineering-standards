# Security standard: CVE prevention and tracking (SV-1..SV-8)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: cargo-deny and cargo-vet gate kit CI
> today (the fetch-kit vet failure of 2026-12-21 is the live exemplar);
> gitleaks and trivy run fleet-side; zizmor gates workflows (4 HIGH
> findings fixed in `2a63c2d`); OMNI-CORE 10, 11d, 11h; estate-keys;
> check-secrets-hygiene (`22cd0de`).

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: prevention is gated by the tools named below; tracking is the registry (SV-5, planned).` |

## Prevention (gated today)

| Id | Rule | Evidence | Why |
|---|---|---|---|
| SV-1 | Kit CI runs `cargo deny` (advisories, bans, licenses) and `cargo vet --locked`; a vet gap fails the build. | GATE | the vet gate caught the serde 1.0.230 gap before release |
| SV-2 | Workflow security lints (zizmor, high severity) fail `security`; template-injection findings are fixed at the source, never ignored. | GATE | the 31/31 red wall was 4 HIGH findings |
| SV-3 | Secrets live in 0600 key files under `~/.config/opencode/keys/` (estate-keys); gitleaks gates commits; no secret reaches a manifest, log, or LLM-fed artifact (CX-8). | GATE (check-secrets-hygiene, gitleaks) | one leak poisons every consumer of the artifact |
| SV-4 | Dependency PRs observe the 11d cooldown; security PRs bypass it by design. | GATE (check-dependabot-cooldown.py) | takedown-window resistance, with an escape hatch |

## Tracking (the CVE database)

| Id | Rule | Evidence | Why |
|---|---|---|---|
| SV-5 | Every HIGH/critical advisory touching an estate crate gets a record in the CVE registry: `estate-registries/cves/` (estate.data kind `estate.registries.cves`; fields: advisory id, crate, affected range, verdict `patched/vexed/accepted`, owner, expiry for accepted). Planned generator `tools/mk_cves.py` follows the registry pattern; the registry lands when the first record needs it (EP-3). | REVIEW (planned GATE) | advisories in a dashboard are a list; records with verdicts are a database |
| SV-6 | An `accepted` verdict carries an expiry and re-review date; silent acceptance is refused (SM-6 shape). | REVIEW | risk accepted forever is risk forgotten |
| SV-7 | VEX statements for non-affected consumers expire and are re-issued (OMNI-CORE 11h). | REVIEW | stale VEX is unauditable |
| SV-8 | A CVE that turns into an incident uses the incident registry (EP-5, IR); the two registries cross-reference by id, never duplicate. | REVIEW (SM-1) | one concern, one home |

## Adopting

SV-1..SV-4 gate today. SV-5's registry lands with the first tracked
advisory; the schema above is the contract the generator implements.
