# 0040: no kit without a named first consumer

- **Status**: Accepted
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (operator instruction, 2026-12-15 session)
- **Relates to**: ADR-0024..0030 (kit re-architecture), ADR-0031 (kit
  release cadence), ADR-0037 (namespace reservations), ADR-0038
  (llm-kit/eval-kit), ADR-0039 (fleet control plane), the loop protocol
  (leverage x frequency / risk)

## Context

The estate's substrate is outrunning its consumption, and the estate's
own telemetry says so. Measured 2026-12-15 (estate-audit, online):
316 crates published under the account; 67 at status `core` (a
consumer suite pins them exactly) and 175 at `support` (published and
active, not yet composed by any suite). The Dec-2026 kit
re-architecture (ADR-0024..0030) added roughly 35 kits in about six
weeks. The audit's ADOPTION section already measures the exact quantity
that matters: dev-tree Cargo.lock consumers per crate, feeding the
M-5/M-6 budget question ("do consumers exist?") with data instead of
assumptions. The constraint is no longer substrate volume. It is
composition: crates that nothing composes are inventory, not
infrastructure, and inventory accrues maintenance debt (pins, MSRV,
vet exemptions, namespace surface) at compound interest.

## Decision

1. **The consumer gate.** An ADR or manifest entry that introduces a
   new L0/L1 kit MUST name its first consumer: a concrete repo that
   will depend on it, and the loop in which that consumption lands. No
   named consumer, no kit. The proposal is rejected at review, not
   deferred to a backlog.
2. **The claim is mechanical.** "Named consumer" means the dependency
   edge the audit can already see (a pin or a consumption row in the
   dev-tree scan), landing within the named loop. A kit that reaches
   its publish without its consumer's dependency landing in the same
   loop is a gate finding, exactly like a pin that drifts.
3. **Prompt-side consumers do not count.** Skills and prompts are not
   dependency edges. Only repos and suites count, because only they
   are measurable.
4. **No retroactive cull, no exemptions.** The existing 175 `support`
   crates are not deleted by this rule; they are the pruning backlog
   the estate-review sweep already tracks. There is no
   "foundational kit" exemption: the substrate that predates this rule
   (uring-kit, engine-core, sql-kit and the rest) is grandfathered by
   adoption, not by exception, and the first exemption is how the rule
   dies.

Rejected: build-ahead (measured outcome: 175 unpinned crates is what
build-ahead yields); strict wait-for-demand (loses the L1 composite
architecture that ADR-0024..0030 deliberately built); a cap on crate
count instead of consumer linkage (counts the wrong thing: one
well-consumed kit per loop beats ten unconsumed ones, and a raw count
cap would say otherwise).

## Consequences

- Kit velocity drops by design, and `core` count becomes the estate's
  headline metric instead of raw crate count.
- The open roadmap layers already satisfy the gate, which is the test
  of the rule's workability: ADR-0038 names clawdius and crawlkit;
  ADR-0039 names offload-build.sh and clawdius fleet work;
  embedding-kit and vector-kit name memory-kit, docs-search, and
  market-intel; schema-kit names the skill and Flutter surfaces;
  plugin-kit names crawlkit analyzers and clawdius mutators.
- ADR review gains one mechanical question: "which repo, which loop?"
  A review that cannot answer it rejects the kit.
- The skygauge January integration plan is unaffected: it is eight
  existing kits gaining their product consumer, which is the behavior
  this rule wants more of.
