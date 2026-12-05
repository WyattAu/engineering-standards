# Estate online audit: CI, README, publish state (sweep A)

Date: 2026-12-05. Scope: all 299 repos in the public `WyattAu` listing
(`gh api users/WyattAu/repos --paginate`), swept live via the GitHub REST API.
Per repo: latest default-branch workflow run (status + conclusion + failing job names),
README.md existence (contents endpoint), last push date, archived flag, fork + parent.
Cross-checked against `estate.yml` (341 registered entries). Sweep script was throwaway;
this document is the record. Confidence: measured, not inferred.

## Summary counts

| metric | count |
|---|---|
| repos in public listing | 299 |
| CI green (latest default-branch run) | 210 |
| CI red | 48 (1 known-pre-existing, 47 not in known-red set) |
| CI in progress (unjudgeable) | 3 (EvergreenImageRegistry, origami-core, vane) |
| latest run cancelled | 1 (SimpleInfrastructureStack) |
| no CI (zero runs on default branch) | 37 |
| README present / absent | 295 / 4 |
| archived | 0 |
| forks | 18 |

An earlier intermediate count of 22 README-less repos was measurement noise
(transient API failures read as 404); all but 4 verified present on recheck.

## RED repos (48)

Known-pre-existing per prior audit notes: flag-kit (chrono), plychart (wasm + docs),
vane (wasmtime), tokenkit (source-lints), sheet-* (own jobs), cargo-semver-checks
(upstream), aileron (legacy rustls stack), os-core / omni-* (own jobs).
Only plychart is still red in this sweep; the rest of the known-red set has recovered
(see bottom section). Every other red row below is a cause not in that set.

| repo | failing jobs | run (first line) | date | registry status | known-pre-existing |
|---|---|---|---|---|---|
| CivitForge | docs / doc-gates | docs | 2026-12-03 | core | no |
| OmniDocs-template | zizmor | security | 2026-12-04 | template | no |
| OmniDotfiles-template | zizmor | security | 2026-12-04 | template | no |
| OmniEmbedded-template | zizmor | security | 2026-12-04 | template | no |
| OmniGo-template | zizmor | security | 2026-12-04 | template | no |
| OmniInfra-template | zizmor | security | 2026-12-04 | template | no |
| OmniLean-template | zizmor | security | 2026-12-04 | template | no |
| OmniPython-template | zizmor | security | 2026-12-04 | template | no |
| OmniR-template | update | renv-update | 2026-12-03 | template | no |
| OmniTS-template | zizmor | security | 2026-12-04 | template | no |
| RunnerImages | build (node, linux/amd64); build (bun, linux/arm64); build (bun, linux/amd64); build (c, linux/amd64) | Nightly | 2026-12-05 | infra | no |
| alertkit | Clippy | CI | 2026-11-22 | support | no |
| aperture-vault | reconcile | vet-reconcile | 2026-12-03 | support | no |
| audiobook-core | quality / test; quality / clippy; quality / deny; quality / coverage; quality / features-matrix; quality / layer; quality / vet; quality / check; quality / embedded | CI | 2026-12-05 | support | no |
| audiobook-shelf | reconcile | vet-reconcile | 2026-12-03 | core | no |
| bot-kit | cpp; rust / layer; rust / check; rust / clippy; rust / test; rust / fmt; rust / vet; rust / coverage | quality | 2026-11-20 | support | no |
| cachyos_sys_dotfiles | Lint & Validate | CI | 2026-12-04 | dormant | no |
| cf-worker-utils | build; lint; test | CI | 2026-11-22 | support | no |
| chisel-doc | fuzz smoke (per harness, 60s each) (crates/js, run); fuzz deep (lexer_object, 15 min); fuzz deep (run, 15 min); fuzz smoke (per harness, 60s each) (crates/cos, lexer_object); fuzz deep (parse_indirect, 15 min); fuzz smoke (per harness, 60s each) (crates/cos, parse_indirect) | fuzz | 2026-12-05 | fork | no |
| clawdius | Dependency Audit; Dependency Lint; Security Gate | Security | 2026-12-05 | infra | no |
| contact-miner | reconcile | vet-reconcile | 2026-12-03 | support | no |
| edureel | zizmor | security | 2026-12-04 | support | no |
| engineering-standards | zizmor | security | 2026-12-05 | core | no |
| ferro | Audit; Secret Scan; Sanitize | Security | 2026-12-05 | core | no |
| font-conformance | deep | conformance | 2026-12-05 | personal | no |
| hydrated-personal-site | deploy-netlify; deploy | Deploy to GitHub Pages | 2026-12-05 | dormant | no |
| ironclaw | Check for new commits | Staging CI (Batched) | 2026-12-05 | fork | no |
| kestrel | docker-integration-soak | Weekly Soak | 2026-11-29 | core | no |
| ldir | Rust macos-latest; Security Audit; Cross-Platform Determinism (macos-latest) | CI | 2026-11-20 | dormant | no |
| ledger-api | docs / doc-gates | docs | 2026-12-04 | core | no |
| nightjar | frontend | ci | 2026-12-04 | support | no |
| oauth-toolkit | security | CI | 2026-12-05 | support | no |
| offcut | backend | Tests | 2026-11-20 | support | no |
| outrider | clean-env-integration | ci | 2026-11-20 | support | no |
| peregrine | fmt; clippy; supply-chain | CI | 2026-11-23 | core | no |
| pipe-kit | quality / coverage; quality / fmt; quality / check; quality / vet; quality / clippy; quality / test | CI | 2026-12-04 | support | no |
| plychart | docs / doc-gates | docs | 2026-12-05 | support | yes |
| polyfont | Security Audit | CI | 2026-12-05 | dormant | no |
| ratelimit | docs / doc-gates | docs | 2026-12-05 | core | no |
| standards | gates | ci | 2026-11-19 | support | no |
| standards-dist | ci | ci | 2026-12-05 | support | no |
| starlight-sites | watchdog | Uptime Watchdog | 2026-12-05 | core | no |
| suture | security-scan | Security | 2026-11-30 | core | no |
| theme-egui | reconcile | vet-reconcile | 2026-12-03 | support | no |
| theme-kit | reconcile | vet-reconcile | 2026-12-03 | support | no |
| uofg_r_mono | update | renv-update | 2026-12-02 | support | no |
| web-estate | web | ci | 2026-11-20 | infra | no |
| webhookkit | reconcile | vet-reconcile | 2026-12-03 | core | no |

Red with new cause: 47 of 48 (all rows above not marked known).
Of those, 28 are estate.yml core/support.

Systematic clusters worth one fix each, not 30:

- zizmor template-injection / unpinned-uses findings (min-severity high): 10 Omni-*-template
  repos + edureel + engineering-standards. First failures observed 2026-12-04 on the
  templates; engineering-standards security (same zizmor job) has failed every run since at
  least 2026-11-14, so this one is long-standing even though absent from the known-red list.
- vet-reconcile `reconcile` job: aperture-vault, audiobook-shelf, contact-miner, theme-egui,
  theme-kit, webhookkit, all first failing 2026-12-03. One shared workflow, one likely cause.
- docs `doc-gates`: CivitForge, ledger-api, plychart (plychart is the known pre-existing docs
  cause), ratelimit.
- R `renv-update`: OmniR-template, uofg_r_mono.

## NO-CI repos among estate.yml core/support (12)

The registry marks these `core` or `support` (published and active), but the default
branch has zero workflow runs:

- advent-of-code (support), last push 2026-11-24
- ai-memory (support) (fork of akitaonrails/ai-memory), last push 2026-11-01
- beat-list (support), last push 2026-11-20
- competition-scout (support), last push 2026-11-25
- context-standards (support), last push 2026-11-19
- crypto-primitives (support), last push 2026-11-25
- cryptopals (support), last push 2026-11-26
- ferro-fresco-spike (support), last push 2026-11-20
- homebrew-suture-merge-driver (support), last push 2026-11-20
- santa-2026 (support), last push 2026-11-24
- sat-kit (support), last push 2026-11-24
- uring-http-kit (support), last push 2026-11-30

## Missing README among estate.yml core/support (4)

- bizkit (support)
- competition-scout (support)
- cryptopals (support)
- hydrated-site (support)

## Archived / fork sanity

- Archived repos: 0. No archived repo is registered as `support`; the specific check the
  audit asked for passes vacuously.
- Forks: 18. Two sanity flags:
  - ai-memory, agentic-awesome-skills, impeccable, graphify are third-party forks registered
    as `support` (published and active); that status reads wrong for vendored upstream code.
  - cargo-semver-checks (fork of obi1kenobi/cargo-semver-checks) is registered as `fork` and
    has zero CI runs: consistent, upstream mirror with no own workflow.

## Registry vs reality gaps

- 43 estate.yml entries are absent from the public GitHub listing (private or deleted):
  18 support, 13 personal, 10 infra, 2 dormant.
- The 18 `support` ones contradict the registry meaning (published and active) at least in
  visibility terms: authbox, clyde-costing-verified, corpus-verification-gap, deploy-webhook-rs,
  eventbusd, flagsd, formalization-audit-protocol, homebite-scraper, lean-library-audit-openai,
  lean-verification-paper, mdm-fleet, outreachkit, pcb-card, problem-vault, siegekit, uofg_physics,
  uofg_robonexus_sumo, uofg_robonexus_sumo_docs.
- text-kit exists on GitHub but is not registered in estate.yml (it is the newest surveyed repo;
  registry entry pending).

## Known-red set status (this sweep)

| repo | known cause | state now |
|---|---|---|
| flag-kit | chrono | green (recovered) |
| plychart | wasm + docs | still red, docs / doc-gates (the docs half) |
| vane | wasmtime | latest run in progress; unjudged |
| tokenkit | source-lints | green (recovered) |
| sheet-core / sheet-engine / sheet-xlsx | own jobs | green |
| cargo-semver-checks | upstream | no CI (fork, expected) |
| aileron | legacy rustls | green |
| os-core, omni-copier-e2e, omni-python-e2e | own jobs | green |

Net: the previously documented red set has almost fully healed; the red mass in this sweep
(47 of 48) is new and dominated by two systematic workflow causes (zizmor gate, vet-reconcile)
rather than 30 independent regressions.
