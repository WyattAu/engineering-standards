# 0039: one fleet control plane (fleet-kit + fleetd)

- **Status**: Accepted
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (operator instruction, 2026-12-15 session)
- **Relates to**: worker-kit, eventbusd, ADR-0023 (Forgejo standby),
  ADR-0030 (CI-CORE), ADR-0037 (namespace reservation)

## Context

Fleet operations are shell-run and repo-scattered. The measured surface
as of 2026-12-15: `offload-build.sh` (git push + detached run on
hosting01, exit code in offload.log), `sys-check`/`sys-save` systemd
timers (dotfiles canon), `estate-watch`, `mcp-fleet-doctor`, `mdm-fleet`,
`hosting-api`, `hosting-dashboard`, `deploy-webhook-rs`,
`eventbus`/`eventbusd`, and `worker-kit` (jittered intervals, graceful
drain, breaker-aware failure budgets, optional leader election, per its
Cargo.toml description). Each piece is sound alone; none shares a
contract. Job submission is implemented at least twice in shell
(offload-build, clawdius fleet work), health signals have three formats
(sys-check stdout, Telegram alerts, MCP doctor output), and no single
surface can answer "what is running where right now" without reading
four repos.

## Decision

One control plane, two crates, three phases:

1. `fleet-kit` - the contract: node enrollment, health-signal envelopes
   in estate.data v1, job submission (argv, env, artifact paths,
   timeout), result retrieval. Reuses worker-kit's leader election and
   breaker semantics; eventbusd topics as transport. The daemon crate
   publishes as `fleet-daemon`, not `fleetd`: the crates.io name
   `fleetd` is held by a 0.0.0 placeholder with no repository field
   (live check, 2026-12-15), so `fleetd` stays the product/binary name
   and the crate follows the `money` → `decimal-money` convention
   (ADR-0037). Both names were free at measurement and are reserved in
   `crates_planned:` at repo creation.
2. `fleetd` - the daemon: one instance on hosting01 as the job farm,
   one agent per workstation for health and local execution. Exit
   codes, logs, and artifacts are addresses, not attachments - the
   offload.log/SCP semantics carry over unchanged.
3. Cutover: `offload-build.sh` becomes a thin fleet-kit client (the
   shell stays the canonical operator interface - scripts are
   canonical, workflows call them); `sys-check` keeps its timer shape
   and Telegram gate but also emits into the health envelope.

Refusals: fleetd does not deliver configuration - chezmoi and ansible
own that plane, and a second config path is how drift is born; no new
queue technology - eventbusd is the transport; no replacing sys-check's
Telegram alerting - fleetd adds a channel, not a replacement.

## Consequences

- "What is running where" becomes one query instead of four repos.
- Compute offloading gains a programmatic API: clawdius fleet work, CI
  shunts, and long soaks submit through one contract instead of bespoke
  SSH choreography.
- The systemd-timer watchdog doctrine stays intact: fleetd instances
  are themselves supervised by timers, and a missing health signal
  remains exactly what sys-check already restarts on.
- worker-kit's leader election gets its first fleet-scale consumer, and
  eventbusd carries a schema'd workload instead of ad-hoc topics.
- fleetd is the tenant contract for hosting01's existing 32-thread/39G
  envelope - it adds no metal and must not breach the docker01
  neighbor's memory budget.
