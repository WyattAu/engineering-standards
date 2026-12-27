# The estate constitution (informative hub)

> **Status: CURRENT (v1.0.0, 2026-12-27).** Informative hub, not a
> standard (SM-1: hubs list and link; they never restate). The estate does
> not enforce principles by virtue lists (PATTERN-CORE R6, R9; SM-14):
> each principle below is enforced by named constructs, most earned
> through incidents (EP-4). A principle whose enforcement is thin is a
> named gap in §Thin spots, not a slogan.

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

## Thin spots (named gaps, 2026-12-27)

1. **Reproducibility adoption**: 11b is advisory with 3 crates hash-verified;
   the principle is enforced nowhere near estate-wide.
2. **Provenance adoption**: 11c at 6/125 checkouts.
3. **Runner hardening**: 11j at 0/125.
4. **Human minimalization has no canon home**: the doctrine lives in fleet
   instructions (global AGENTS.md) and DL-6/UO-2; promoting it into a canon
   (a HUMAN-OPS section of DELIVERY or a fleet canon) is owed an ADR.

Per SM-14, these are the constitution's enforcement debts: each gets a
pilot, a gate, or an explicit template-only scoping at the quarterly sweep.
