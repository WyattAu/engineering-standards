# 0038: llm-kit and eval-kit: the typed LLM interface and its verifier

- **Status**: Accepted
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au (operator instruction, 2026-12-15 session)
- **Relates to**: ADR-0024 (enc-kit), ADR-0026 (math-kit), ADR-0027
  (observability planes), ADR-0030 (CI-CORE), ADR-0037 (namespace
  reservation), the io-lanes canon

## Context

The estate's product surface is majority-agent - clawdius's LLM mutator,
crawlkit's analyzer authoring, market-intel, the ECC skill stack - but the
Rust side has exactly one LLM-adjacent crate: `model-router` (per-model
pricing, USD budget tracking, task-class routing with fallback chains,
per its Cargo.toml description, reviewed 2026-12-15). `tokenkit` is JWT,
not LLM tokens. Every provider call outside model-router is either
hand-rolled per repo or made from prompt-side harnesses with no type
contract. Verifiers are equally uncontracted: clawdius's evaluator is a
shell-string hook, crawlkit's analyzers gate through an in-process
registry, and ECC's eval doctrine (eval-harness) is a prompt, not a
mechanical oracle. The substrate this layer needs already exists: fetch-kit
(HTTP transport), conformance-kit (golden fixtures), estate.data v1
(envelopes), worker-kit (budgets/breakers), and the io-lanes canon that
assigns IO to a trait and pure logic to the wasm lane. What is missing is
the layer itself.

## Decision

Two crates, built one loop each, names reserved per ADR-0037 at repo
creation:

1. `llm-kit` - the typed provider interface. Transport behind a trait
   (io-lanes lane 3; fetch-kit as the default adapter), streaming-first,
   tool-call normalization to one estate-wide event shape, structured
   output validated against the caller's schema, usage/cost events on
   the ADR-0027 observability plane feeding model-router's budget
   ledger. OpenAI-compatible HTTP first - it covers the majority of the
   estate's current calls; further providers land as trait impls.
2. `eval-kit` - the verifier contract. A `Verifier` trait (pure logic,
   no_std core per lane 4), golden fixtures through conformance-kit,
   verdict envelopes in estate.data v1, pass@k / pass^k reporting as
   plain data. clawdius's evaluator hook and crawlkit's analyzer gates
   are the first two consumers; ECC's eval-harness skill becomes its
   prompt-side projection.

Refusals: no model inference in either crate (routing stays in
model-router; serving stays external); no prompt templating language
(prompts are caller data, not kit API); no vendor SDK as the trait (the
trait is the contract; SDKs are adapters behind it).

## Consequences

- Hand-rolled provider code in product repos becomes a review finding,
  the same way non-substrate IO code already is.
- model-router stops parallel-accounting cost: usage events come from
  llm-kit, so routing, budgets, and attribution share one ledger.
- clawdius promote gates and ECC eval claims gain a mechanical oracle;
  "the evaluator passed" becomes a verdict envelope, not a shell exit
  code.
- Provider API changes (new response shapes, MCP tool dialects) land as
  adapter changes; breaking the trait itself requires an ADR.
- Both names were free on crates.io as of the ADR-0037 audit; they are
  reserved in `crates_planned:` when the repos are created, before
  first publish.
