# The estate constitution (informative hub)

> **Status: CURRENT (v1.1.0, 2026-12-27).** 22 principles in two tables.
> Informative hub, not a standard (SM-1: hubs list and link; they never
> restate). The estate does not enforce principles by virtue lists
> (PATTERN-CORE R6, R9; SM-14): each principle below is enforced by named
> constructs, most earned through incidents (EP-4). A principle whose
> enforcement is thin is a named gap in §Thin spots, not a slogan.

## The twelve principles and their enforcement

| # | Principle | Enforced by | Gates |
|---|---|---|---|
| 1 | Immutability and idempotency | T27 (immutable double-entry ledger), T33 idempotency barriers (mandatory at N02), T8 capability algebra, P7 snapshot cursors; append-only registries (incidents, velocity) | review vs N02/N03; NS-3/4 for money |
| 2 | Determinism and reproducibility | 11b (buildinfo, double-build), data-envelope rule 5 (sorted maps, identical bytes), T36 deterministic simulation, SC-6 golden vectors, seeded generation (REQ-WIRE-007), Nix flake pins (OMNI 4), committed lockfiles (11d) | buildinfo advisory; vector regen in canon CI |
| 3 | Declarative over imperative | T43 declarative UI reconciliation; fleet = chezmoi + ansible; devShell = Nix flake (OMNI 4); config = TOML registries (FM-5, estate.yml, standards.yml); CI = CI-CORE contract | check-layers, estate-audit, build.sh --check |
| 4 | Reversibility and blast radius | T1/T2/T3 triage before rigor (global AGENTS), DL-5, DB-6 expand-contract migrations, P58 risky-release rehearsal, ADR-0046 small units, TR-7 stated delivery semantics | review (DL-5); registry gate on migrations |
| 5 | Explicit over implicit | T1 parse-don't-validate at every boundary; NS-1/NS-5/NS-8 (scale, unit, time zone in the type); FM-8 (absence means one thing); CX-11 (ambiguity routes to the user, never guessed); SM-3 (RFC 2119) | review vs N-nodes; doc-lint |
| 6 | Human requirement minimalization | watchdogs over hope (systemd timers restart on missed health; timers and files, never intention); sys-check/sys-save/sys-sync gated automation; dependabot auto-merge (UO-2); DL-6 detached waits; CX-11 asks only when ambiguity is real; 11i contracts so agents never re-ask | fleet timers (sys-check hourly); UO-6 weekly measure |
| 7 | Token usage minimalization | CONTEXT-CORE L0..L4 budgets, CX-1 lowest-layer rule, never-feed list; context-economy discipline; hub documents (this file, VERSION-MAP, standards-map) link instead of restate | skill_audit, voice-lint, budget checks |
| 8 | Fail fast and short feedback loops | DL-4 cheapest-first verification ladder; DL-6 waits over two minutes run detached; ADR-0036 time-sliced gates (fast lane on PR, deep sweeps nightly); 11e retry-once-with-flake-data; OMNI 7 allowed-fail experimental leg; OMNI 6 pre-commit mirrors CI | nextest, ADR-0036 schedules |
| 9 | Observability and provenance | MS-1..14 evidence classes and budgets; P42 wide events; 11c build provenance; 11b input records; estate.data `updated_at`/`generated_by`; PROVENANCE.yml pins (SC-11); IR-6 detection-path labels | estate-audit, spec-audit; adoption gaps below |
| 10 | Defence in depth and least privilege | OMNI 10 least-privilege workflow permissions; 11j runner hardening; SV-1..4 (deny, vet, zizmor, gitleaks); P4 Sensitive<T>; P41 tenant RLS; DB-3 constraints at the storage boundary; SV-3 key files 0600; AB-4/AB-5 FFI edges; P50 capability sandboxes | zizmor, gitleaks, check-secrets-hygiene, vet |
| 11 | Everything as Code | OMNI 1 (scripts canonical; CI mirrors); 11i (AGENTS.md the single contract; pointers never forks); OMNI 4 (flake devShell); EP-1 fixed point (every artifact is generator, generated, axiom, or observation); gated fleet sync (inv-fleet-sync) | estate-audit, llms gate, lease hooks |
| 12 | Graceful degradation | P93 fail-operational design (N28); P51 circuit breakers; P23 AbortScope guards; watchdog restarts; IR-2 honest severity tiers; ADR-0051 capacity exceptions (mirror CI degrades, nothing pretends); DL-8 unrelated red gates documented, not blocking | review vs N28; registry validation |

## Governance principles (13-22)

| # | Principle | Enforced by | Gates |
|---|---|---|---|
| 13 | Subsidiarity and paved roads | The paved road is the substrate: Omni templates, kit catalog, L0-L1 kits, ADR-0046 ladder; decisions live at the lowest competent level (repo AGENTS contracts, CODEOWNERS, estate.yml ownership); deviations need an ADR (OMNI header, PATTERN baseline tier, layers rule 5 no-waivers) | estate-audit, check-layers, check-repo-crate-alignment |
| 14 | Symmetry of risk and accountability | estate.yml owner field, CODEOWNERS (RH-2), ADR deciders, IR records with owners, SM-6 exceptions carry owner+expiry, PK-7 yank decisions recorded | check-hygiene, registry validation |
| 15 | Epistemic hygiene (fact / intent / history / speculation) | Facts: DOC-STYLE §2 (claims cite enforcement) + SM-4 evidence classes; intent: REQ tables (SC-4); history: ADRs and incidents, append-only, superseded-keeps-text (SC-5, EP-5); speculation: DRAFT stamps, frontier-tier pilots, predictions scored only at gates (SPEC-CORE §5.4); AGENTSPEAK state markers replace hedges | doc-lint, spec-audit, voice-lint, mk_incidents |
| 16 | Lifecycle completeness and designed obsolescence | SC-5 + STANDARDS-CORE §6 stamps (DRAFT..SUPERSEDED, tombstones §9); AP-5/6 deprecation with removal dates; UO-4 stale closure; SM-6 and SV-7 expiries; SM-14 zero-adoption retirement; PK-7 yank-as-decision | doc-lint stamps, index sweep, vet gate |
| 17 | Conservation of attention | CONTEXT-CORE budgets and never-feed list; CX-1 lowest layer; IR-2 three honest severities (R8: no P0 inflation); DL-6 detached waits; single pager (sys-check); hub documents route instead of dump | skill_audit, voice-lint, context-audit |
| 18 | Empirical verification over theoretical confidence | AGENTS rule 1 (measure, never assume); SM-5 thresholds with sources; DL-3 red-test-first; OP-1 baselines before optimization; SC-6 oracles; T49 generator+verifier; 11b double-build | release-gate, nextest, benches |
| 19 | Semantic isolation and anti-corruption boundaries | T13 functional core; io-lanes (IO behind traits); DB-8 single access path (sql-kit); TR-3 no bespoke framing outside wire-kit; EP-6 one term one home (ontology); ADR-0037 namespace reservations; naming-convention | check-layers, ontology lint, naming gate |
| 20 | Optionality and last responsible moment | EP-3 (extract at three consumers, not before); X7 doctrine (concrete code today); unit ladder (module before crate, ADR-0046); frontier tier = pilot + ADR, no estate dependency without a second pilot; 11d cooldowns keep adoption reversible | review; lint candidates queue |
| 21 | Digital sovereignty and exitability | Forgejo canonical + self-hosted runners (ADR-0051); bidirectional mirrors; Apache-2.0 (STANDARDS-CORE §8); open formats only (FM: TOML/JSON/Markdown/CSV/Parquet); estate.data self-describing state; vendored forks where sovereignty requires (tao, tauri, wry) | REUSE gate, FM rules, format audit (planned) |
| 22 | Socio-technical congruence (inverse Conway) | repo = unit of consistency (OMNI 3); crate = unit of reuse = CODEOWNERS unit (RH-2); ADR-0046 ladder keeps architecture and ownership aligned by construction. Honest note: with a single owner the congruence is trivially satisfied; the mapping becomes load-bearing when ownership diversifies | check-hygiene; ownership-vs-architecture audit owed (thin spot) |

## Decision topology (thin spot 5, drawn)

| Decision class | Level | Owner | Record |
|---|---|---|---|
| Estate-wide invariants, canon changes | L0/L1 canon repos | Wyatt Au + ADR | ADR + version bump (SM-7) |
| Which standard applies to a repo | each repo | repo CONSTRAINTS.md (CN) | manifest + pins (CN-2) |
| Crate API and version | crate repo | crate owner via release gate | release-gate + semver-checks |
| Schema and data kinds | owning repo | estate.data `ver` bump | data-envelope rule 3, kinds registry |
| Cross-repo extraction | estate-registries | EP-3 evidence + operator (EP-8) | lint candidates queue |
| Incidents and invariants | estate-registries | EP-4/EP-5 | incident records |
| Fleet and hosts | dotfiles/SimpleInfrastructureStack | fleet owner (issue queue #264) | claims registry |
| Exceptions to any gate | the artifact the gate reads | SM-6: owner + expiry, fail closed | the gate's exception surface |

Subsidiarity in one line: a decision is made at the lowest level that has
the evidence; the paved road is what remains when no one has to decide.

## Thin spots (named gaps, 2026-12-27)

5. **Decision topology map (13)**: who decides what, at which level, is
   practiced (repo contracts, CODEOWNERS, estate.yml) but never drawn as
   one map; the paved road is documented, the decision rights are not.
6. **Ownership-vs-architecture audit (14, 22)**: CODEOWNERS coverage is
   gated (16/125) but unowned modules and owner-per-module symmetry are
   unmeasured (batch-2 items 59 and 88, still open).

1. **Reproducibility adoption**: 11b is advisory with 3 crates hash-verified;
   the principle is enforced nowhere near estate-wide.
2. **Provenance adoption**: 11c at 6/125 checkouts.
3. **Runner hardening**: 11j at 0/125.
4. **Human minimalization has no canon home**: the doctrine lives in fleet
   instructions (global AGENTS.md) and DL-6/UO-2; promoting it into a canon
   (a HUMAN-OPS section of DELIVERY or a fleet canon) is owed an ADR.

Per SM-14, these are the constitution's enforcement debts: each gets a
pilot, a gate, or an explicit template-only scoping at the quarterly sweep.
