# Endpoints standard (EN-1..EN-10)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** The wire contract every estate HTTP service exposes.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `scripts/check-endpoints.py` (against a running service) |

## Scope

In scope: the HTTP surface of every estate service (anything a human or a
probe can curl). Out of scope: ingress, TLS, and routing (services01/traefik
own those), client libraries (API-STANDARD owns them), and MCP tool surfaces
(CONTEXT-CORE CX-7 owns their descriptions).

## The rule this standard encodes

**Every estate service answers the same three probes in the same shape, so
monitoring and humans never learn a service-specific dialect.** Everything
else below binds existing substrate (PATTERN-CORE mandatory sets, http-error,
oauth-toolkit) to the wire; it restates nothing (SM-1).

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| EN-1 | Every service exposes `/healthz` (liveness: 200 when the process is up), `/readyz` (readiness: 200 ready, 503 with a reason body when not), and `/metrics` (Prometheus text). | GATE (`scripts/check-endpoints.py`) | uniform probes make monitoring uniform |
| EN-2 | Probes are unauthenticated and unversioned: never `/v1/healthz`. | REVIEW | orchestrators cannot negotiate versions to ask "are you alive" |
| EN-3 | `/readyz` reports dependency truth: a service that cannot reach its store is 503, not 200 with a warning field. | REVIEW | a lying readiness probe schedules traffic onto a corpse |
| EN-4 | Application errors map `http-error` stable codes; the body is `{"error":{"code":<int>,"message":<string>}}`, `details` omitted when empty. | REVIEW | one error shape per estate; codes come from one registry |
| EN-5 | Paths are versioned from the first breaking change: `/v1/...`; a breaking change ships as `/v2` with a sunset date for `/v1`. | REVIEW | versioning is how breaking changes stop being surprises |
| EN-6 | Resource paths are lowercase kebab, plural nouns, no verbs; actions are subresources. | REVIEW | one URL grammar across services |
| EN-7 | Paginated collections use P7 keyset cursors (PATTERN-CORE N01); offset pagination is refused (R5). | GATE (review vs N01) | SM-1: the pattern canon owns it |
| EN-8 | Mutating endpoints carry idempotency barriers (T33/N02); the header is `idempotency-key`. | GATE (review vs N02) | retries are a fact of networks |
| EN-9 | Authentication is OIDC via `oauth-toolkit`; the unauthenticated surface is enumerated in the repo's THREAT-MODEL. | REVIEW | the anonymous surface must be a decision, not an accident |
| EN-10 | Rate limits on inbound endpoints are declared per endpoint in config, not hard-coded; outbound clients use P24/P27. | REVIEW | limits change; literals do not |

## Gate

`scripts/check-endpoints.py --base http://127.0.0.1:PORT` verifies EN-1's
probe shapes and exits nonzero on drift. Service repos wire it into their
test suite against a spawned instance (TEST); until then the index row is
`declared`.
