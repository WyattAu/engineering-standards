# 0023: Forgejo CI is a tier-A standby or nothing

- **Status**: Accepted (2026-12-15)
- **Date**: 2026-11-29
- **Deciders**: Wyatt Au, 2026-12-15
- **Relates to**: OMNI-CORE.md invariant 12 (Forgejo adapter), ROADMAP.md M-4, SimpleInfrastructureStack AGENTS.md (runner notes)

## Context

GitHub hosts real CI for 237 of 251 local repos; 18 carry
`.forgejo/workflows` mirrors. The estate's act_runner instances fail at the
actions layer during container setup (workflows fall back to plain git, no
`actions/checkout`), so Forgejo CI is a crippled simulacrum: green dots that
check out nothing. The fleet has one documented GitHub rate-limit takedown,
which argues for a standby; half-working mirrors argue for honesty.

## Options considered

1. **Fix the container layer, keep tier-A standby** (recommended): repair
   act_runner container setup; keep `.forgejo/workflows` only on tier-A
   repos; scripts stay canonical (invariant 12), so the mirror remains a
   thin adapter.
2. **Fix nothing, demote to mirror-presence**: delete the 18 workflow
   files, keep Forgejo as a push mirror only. Zero CI capability during a
   GitHub outage, but no false signal either.
3. **Fix nothing, keep everything** (rejected): green-dot theater; a
   standby that cannot run is worse than none.

## Decision

Option 1, sequenced after the fix lands on one runner; until then option 2
applies to the 18 files. Decision deadline: 2027-02-27 (roadmap review).

## Consequences

Option 1 keeps a working standby once one runner verifies the actions layer; option 2 trades that capability for honest signal. The update below records where that verification stands, which is what governs reversal.

## Update 2026-12-09

Owner reports the Forgejo service itself is operational. That settles
the service question, not the CI-standby question this ADR decides:
the act_runner crippled-checkout finding above still needs one runner
re-verified before option 1 can be accepted. Status stays Proposed
until that verification; the 2027-02-27 deadline is unchanged.

## Update 2026-12-15

The acceptance test this ADR required is met. One estate runner
(`hosting01-kit`, forgejo-runner v13.3.0, docker-ce 29.10.2, labels
`kit-probe`/`kit-rust`) executed a probe workflow end to end on
`wyatt_admin/forgejo-acceptance` (run 10, task 143074): `actions/checkout@v4`
fetched and ran as a node24 action, produced a checked-out workspace
("CHECKOUT OK"), and the job succeeded. Option 1 is accepted; Status moves
to Accepted.

Environment constraint discovered and paid during verification: node24 JS
actions fail at child spawn with `read ENOTCONN` under docker <=26.1.5
(docker.io 26.1.5+dfsg1); the forgejo-runner v12 line shares the failure,
v13 verified. Kit runners require docker-ce >=29.

Direction change: the GitHub Actions billing refusal (2026-12-15) inverts
primary and standby. Forgejo becomes the estate CI origin and GitHub a
read-only mirror; that decision is recorded in ADR-0035, which supersedes
the standby framing of this ADR. The verification requirement above
remains the gate that unblocked it.
