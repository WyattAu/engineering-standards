# Transport standard (TR-1..TR-8)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: the estate substrate exists end to end
> (shm-rings, uds-kit, wire-kit, uring-http-kit, outbox-kit, breaker,
> throttle-kit, oauth-toolkit); the mmo-server-challenge campaign measured
> the cost of transport choices at scale (9k vs 21-28k concurrent players).

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: selection contract; each transport's kit owns its conformance tests.` |

## Selection matrix (normative)

| Distance | Task | Transport |
|---|---|---|
| same process | hot path | channels, `Arc` swap; no IPC |
| same host | hot path, zero-copy | `shm-rings` |
| same host | control plane | `uds-kit` |
| estate perimeter, cross-host | bulk/framed | TCP + wire-kit frames |
| untrusted edge, cross-host | request/response | TLS + HTTP/2 or QUIC (`uring-http-kit`), OIDC (`oauth-toolkit`) |
| services, cross-host | events | `outbox-kit` (T32) + CDC |
| anything | outbound client | breaker + retry budgets (P51, P24) |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| TR-1 | A new connection starts from the matrix; deviations name the matrix row they escape and why. | REVIEW | the substrate was built so this is a lookup, not a design session |
| TR-2 | Same-host hot paths use `shm-rings` before sockets; UDS is the fallback when shared memory lifecycle does not fit. | REVIEW | a socket loop costs what a memcpy costs to avoid |
| TR-3 | Framing inside the estate is wire-kit frames; bespoke byte protocols are refused. | REVIEW (refusal) | one framing canon: versioning, vectors, conformance |
| TR-4 | Traffic crossing the estate perimeter is TLS with OIDC authentication; plain TCP never terminates off-host. | REVIEW | the perimeter is where trust ends |
| TR-5 | Event delivery between services is transactional outbox (T32); fire-and-forget datagrams are refused for state-changing events. | REVIEW | dropped events are silent data loss |
| TR-6 | Raw UDP is allowed only with a committed application-layer reliability design (ACK, retransmit, ordering: the tidepool-uring exemplar) and P103 time budgets. | REVIEW | loss is a network property; "0 packet loss" means the recovery semantics, stated |
| TR-7 | Every link documents its delivery semantics: at-most-once, at-least-once (with T33 idempotency), or exactly-once (via T32+T33). | REVIEW | consumers program against the semantics, not the hope |
| TR-8 | MTU, buffer sizes, and batching are measured (MS ladder), not guessed; a transport change without a before/after number is refused. | MEASURE | the campaign gap was process, and process starts with numbers |
