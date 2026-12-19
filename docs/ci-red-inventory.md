# Estate-wide CI red inventory

Status: current as of 2026-12-19. One row per repository whose latest GitHub Actions run was not green.

## Scope and method

- Source: `gh repo list WyattAu --limit 600` returned 375 repositories (329 public, 46 private).
- Per public repository: `gh run list -R WyattAu/<repo> --limit 1 --json status,conclusion,name,databaseId`.
- Private repositories are skipped: their CI is Forgejo, not GitHub Actions.
- Cause probe: `gh run view <id> --log-failed`, first error line only. No deep triage.
- Caveat: the latest run is the most recent run across all branches, so a red row can come from a pull-request branch rather than the default branch.
- Repos with no runs returned are mostly mirrors or forks with workflows disabled (tauri, wry, pier, cargo-semver-checks, luaotfload, latex2e, ...).

## Totals

| Class | Count |
|---|---|
| GREEN (latest run success) | 137 |
| GREEN (latest run skipped) | 2 |
| RED (latest run failed) | 140 |
| RED (action required, awaiting approval) | 35 |
| RED-PENDING (queued or in progress) | 3 |
| NO-RUNS (no run returned) | 12 |
| PRIVATE (skipped, Forgejo CI) | 46 |
| Total repositories | 375 |

Requested roll-up: green 139, red 175, pending 3, no-runs 12, private 46.

## Triage priority (top 5)

| Rank | Repo | Signal | Why first |
|---|---|---|---|
| 1 | hdwallet | cargo-deny: advisories FAILED, licenses FAILED | Wallet and key handling: a security advisory or a license violation here is the highest blast radius in the estate. |
| 2 | suture | security scan: 65 vulnerabilities found | Supply-chain and security surface, and the count is large enough that the scan itself may be misconfigured. |
| 3 | billing-kit | cargo-deny: advisories FAILED | Money path: billing logic with a known-advisory dependency. |
| 4 | ledger-pg | cargo-deny: advisories FAILED | Money path: ledger persistence with a known-advisory dependency. |
| 5 | uring-kit | cargo updater: socket2 dependency_file_not_resolvable | Core kit: the io_uring substrate under vane, uring-http-kit and pgrust cannot resolve its dependency graph. |

Next tier, same reasoning one level down: oauth-toolkit and marketdata-kit (cargo-deny or cargo-vet), executor-kit (cargo doc failure on exec-driver), fetch-kit and aperture-vault (awaiting approval), config-kit and chaos-kit (workflow cannot create PRs).

## Red list: failed runs (140)

| Repo | Workflow | Run ID | First error line |
|---|---|---|---|
| CivitForge | docs | 49466844393 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| EvergreenShims | CI | 49212963111 | error[E0433]: cannot find `CertBundleStore` in `shim_core` |
| OmniDocs-template | security | 50316688176 | ##[error]Process completed with exit code 14. |
| OmniGo-template | security | 50315854457 | ##[error]Process completed with exit code 14. |
| OmniLaTeX-docker | Docker Image CI/CD | 49366980091 | #15 22.57 invoke-rc.d: policy-rc.d denied execution of restart. |
| OmniRust-template | security | 50317346306 | ##[error]Process completed with exit code 14. |
| OmniTS-template | security | 50319001682 | ##[error]Process completed with exit code 14. |
| RunnerImages | Nightly | 50262610604 | FAIL: Compressed size 287MB exceeds budget 275MB |
| Tachyon | .github/workflows/sbom_generation.yml | 49224172582 | failed to get run log: log not found |
| aileron | CI | 49829328957 | failed to get run log: log not found |
| alertkit | CI | 49162293202 | error: `cargo vet --locked` failed; the following packages need coverage: |
| alloc-kit | .github/workflows/ci.yml | 49354014430 | failed to get run log: log not found |
| amm-core | CI | 49444504985 | error: cannot create the lock file /home/runner/work/amm-core/amm-core/Cargo.lock because --locked was passed to prevent this |
| ap-kit | quality | 49467163963 | ##[error]Process completed with exit code 100. |
| api-types | CI | 49657786437 | ##[error]Process completed with exit code 255. |
| argus | ci | 49467176068 | error: unused `async` for async trait impl function with no `.await` statements |
| audiobook-conformance | vet-reconcile | 49833739564 | ERROR × `cargo metadata` exited with an error: |
| audiobook-core | vet-reconcile | 49833932462 | ERROR × `cargo metadata` exited with an error: |
| audiobook-shelf | vet-reconcile | 49834481204 | ERROR × `cargo metadata` exited with an error: |
| axum-server | CI | 49657807027 | ##[error]Process completed with exit code 1. |
| barbican | CI | 49657824189 | error: `cargo vet --locked` failed; the following packages need coverage: |
| bench-hub | CI | 49649192063 | ##[error]Process completed with exit code 1. |
| billing-kit | CI | 49657830713 | advisories FAILED, bans ok, licenses ok |
| bizkit | ci | 49737579861 | error: `cargo vet --locked` failed; the following packages need coverage: |
| cachyos_sys_dotfiles | CI | 50403934250 | fatal: [localhost]: FAILED! => {"changed": false, "cmd": ["/usr/sbin/systemctl"], "msg": "System has not been booted with systemd as init system (PID 1). Can't |
| chaos-kit | vet-refresh | 49679022662 | ##[error]GitHub Actions is not permitted to create or approve pull requests. - https://docs.github.com/rest/pulls/pulls#create-a-pull-request |
| chisel-doc | fuzz | 50271442754 | error: no such command: `fuzz` |
| civil-date | .github/workflows/ci.yml | 48307824707 | failed to get run log: log not found |
| clock | CI | 49657908005 | advisories FAILED, bans ok, licenses ok |
| config-kit | vet-refresh | 49679242374 | ##[error]GitHub Actions is not permitted to create or approve pull requests. - https://docs.github.com/rest/pulls/pulls#create-a-pull-request |
| conformance-kit | CI | 49444567904 | return Err(FixtureError::NotEnvelope); |
| contact-miner | vet-reconcile | 49834573360 | fatal: could not read Username for 'https://github.com': No such device or address |
| crawlkit | Dependency Audit (Daily) | 50288787727 | pnpm cache is not found |
| crdt-demo | CI | 49459935250 | error: used `unwrap()` on a `Result` value |
| cryptkit | docs | 49658914697 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| cryptopals | CI | 48670560522 | error: `cargo vet --locked` failed; the following packages need coverage: |
| cuda-hearts | CI | 49044515254 | (no error line extracted) |
| delta-kit | CI | 49658931393 | advisories FAILED, bans ok, licenses ok |
| detonate-mcp | CI | 49459963852 | error: No solution found when resolving dependencies for split (markers: python_full_version >= '3.14') |
| docs-compiler | CI | 49423696016 | advisories FAILED, bans ok, licenses ok |
| docs-pipeline | CI | 49658950207 | advisories FAILED, bans ok, licenses ok |
| docs-proof | CI | 49425948791 | advisories FAILED, bans ok, licenses ok |
| docs-search | CI | 49425111786 | advisories FAILED, bans ok, licenses ok |
| docs-symbols | CI | 49433484408 | advisories FAILED, bans ok, licenses ok |
| docs-witness | CI | 49433152072 | advisories FAILED, bans ok, licenses ok |
| ds-kit | .github/workflows/ci.yml | 49635708141 | failed to get run log: log not found |
| enc-kit | CI | 49241733950 | error: `cargo vet --locked` failed; the following packages need coverage: |
| engine-core | ci | 49737587866 | error: empty line after doc comment |
| eval-kit | security | 50316818373 | ##[error]Process completed with exit code 14. |
| eventbus | CI | 49659008070 | error: `cargo vet --locked` failed; the following packages need coverage: |
| executor-kit | ci | 50211965962 | error: running cargo-doc on crate 'exec-driver' failed with output: |
| factors-kit | CI | 49444603113 | error: `cargo vet --locked` failed; the following packages need coverage: |
| feedkit | CI | 49219655303 | printf '::error::install-action: %s\n' "$*" |
| ferro | Security | 50227672529 | ##[error]Process completed with exit code 1. |
| flag-kit | docs | 49659032755 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| flaglab | ci | 49460021909 | ##[error]Process completed with exit code 1. |
| fleet-kit | security | 50317605746 | ##[error]Process completed with exit code 14. |
| font-conformance | conformance | 50268198316 | thread 'hostile_paths_never_panic_and_fill_total' (3264) panicked at tests/panic_smoke.rs:87:5: |
| font-model | ci | 49460025501 | error: `cargo vet --locked` failed; the following packages need coverage: |
| forgeyard | docs | 49737594601 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| graphify | CI | 49837616977 | check FAILED (skill artifacts have drifted): |
| graphkit | CI | 49239263931 | error: `cargo vet --locked` failed; the following packages need coverage: |
| hash-kit | CI | 49170256820 | error: `cargo vet --locked` failed; the following packages need coverage: |
| hdwallet | CI | 49659086061 | advisories FAILED, bans ok, licenses FAILED |
| hosting-api | quality | 49462054855 | error: `cargo vet --locked` failed; the following packages need coverage: |
| http-error | CI | 49659118025 | error: no matching package named `error-codes` found |
| http-kit | ci | 49649229206 | ERROR × You must run 'cargo vet init' (store not found at /home/runner/work/http- |
| invoice-kit | docs | 49460129268 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| ironclaw | Staging CI (Batched) | 50414609362 | fatal: couldn't find remote ref main |
| json-envelope | CI | 49659162922 | advisories FAILED, bans ok, licenses ok |
| kestrel | CI | 49241453600 | error: running cargo-doc on crate 'kestrel-engine' failed with output: |
| latent-oracle-data | docs | 49460142017 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| ldir | Fuzz | 50293610536 | Cache not found for input keys: fuzz-cargo-b32c9b8bb7ad12708e8c104ccc1db1097d35420d5ea58e006c6ae273c85346d8, fuzz-cargo- |
| ledger-pg | quality | 49467372607 | advisories FAILED, bans ok, licenses ok |
| leptos-crypto-ws | CI | 49659230645 | advisories FAILED, bans ok, licenses ok |
| leptos-macro | CI | 49659248184 | error: `cargo vet --locked` failed; the following packages need coverage: |
| leptos-map-search | CI | 49659257685 | advisories FAILED, bans ok, licenses ok |
| leptos-sparkline | CI | 49659267084 | advisories FAILED, bans ok, licenses FAILED |
| leptos-stale-indicator | CI | 49659275101 | advisories FAILED, bans ok, licenses ok |
| llm-kit | security | 50319440301 | ##[error]Process completed with exit code 14. |
| lru-policy | CI | 48509643515 | iai_callgrind_runner: Error: iai-callgrind-runner (0.16.2) is newer than iai-callgrind (0.16.1). Please update iai-callgrind to '0.16.2' in your Cargo.toml file |
| mail-sync-kit | CI | 49467383694 | error: `cargo vet --locked` failed; the following packages need coverage: |
| mailkit | docs | 49659285573 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| marketdata-kit | CI | 49352791830 | error: `cargo vet --locked` failed; the following packages need coverage: |
| math-kit | CI | 49367564605 | error: `cargo vet --locked` failed; the following packages need coverage: |
| mcp-sentinel | ci | 49352845582 | error: `cargo vet --locked` failed; the following packages need coverage: |
| nightjar | Main Branch Build | 49366893439 | ##[error]Process completed with exit code 1. |
| oauth-toolkit | CI | 49659331422 | advisories FAILED, bans ok, licenses ok |
| ontokit | CI | 49441557256 | error: `cargo vet --locked` failed; the following packages need coverage: |
| otel-stack | CI | 49659377307 | error: no matching package named `otelkit` found |
| otelkit | CI | 49659386907 | error[E0432]: unresolved import `tracing_opentelemetry` |
| paginate | CI | 49659404138 | error: `cargo vet --locked` failed; the following packages need coverage: |
| pay-kit | docs | 49460280118 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| pdfcraft | Windows ARM64 | 48857916770 | {"repo":"WyattAu/pdfcraft","run_id":"48857916770","correlation_id":"b28ee160-2dc6-4e63-b72e-2af710f67521","working_directory":"D:\\a\\pdfcraft\\pdfcraft","api_u |
| peregrine | CI | 49139480234 | ##[error]Process completed with exit code 1. |
| pipe-kit | CI | 49457582147 | error: `cargo vet --locked` failed; the following packages need coverage: |
| plychart | CI | 49467421058 | error: this function has too many arguments (8/7) |
| policylens | CI | 50426477925 | {"repo":"WyattAu/policylens","run_id":"50426477925","correlation_id":"b9edc8c1-082b-4dcf-bcb9-391694258ffc","working_directory":"/home/runner/work/policylens/po |
| polyfont | CI | 49448172445 | error[E0425]: cannot find function `language` in crate `tree_sitter_rust` |
| poolkit | docs | 49460308312 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| ratelimit | docs | 49659461333 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| report-kit | docs | 49460323537 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| scim-kit | docs | 49659490628 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| shared-state | docs | 49659498878 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| shm-rings | docs | 49474730673 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| shroom-theme | CI | 48447375373 | npm cache is not found |
| sieve-kit | docs | 49933110906 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| signalkit | ci | 49460380462 | error: `cargo vet --locked` failed; the following packages need coverage: |
| skillkit | ci | 49460396198 | error: `cargo vet --locked` failed; the following packages need coverage: |
| spec-standards | ci | 50090797676 | ##[error]Process completed with exit code 1. |
| standards-dist | ci | 50427225051 | voice-lint: FAIL (2 finding(s), strict) |
| starlight-content-guard | docs | 49460406954 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| starlight-cross-domain-sync | docs | 49460410983 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| starlight-interactive-islands | docs | 49460416291 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| starlight-katex | docs | 49463304980 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| starlight-kit | docs | 49460427476 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| starlight-multi-site | docs | 49051217893 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| statement-camt | docs | 49463312442 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| suture | CI | 49838158646 | error: 65 vulnerabilities found! |
| tape-kit | CI | 50429535205 | ##[error]Process completed with exit code 1. |
| tauri-preset | CI | 49463337390 | Error: The cwd: /home/runner/work/tauri-preset/tauri-preset/tauri-scaffold/src-tauri does not exist! |
| testkit | CI | 49665353467 | advisories FAILED, bans ok, licenses ok |
| theme-egui | vet-reconcile | 49833684186 | ERROR × `cargo metadata` exited with an error: |
| theme-kit | vet-reconcile | 49834533063 | ERROR × `cargo metadata` exited with an error: |
| tokenkit | conformance | 49665363733 | error: duplicated attribute |
| traefik-setup | CI | 49665369167 | ##[error]Process completed with exit code 124. |
| traefik-stack | Test and Deploy Traefik Stack | 49463433048 | ##[error]Process completed with exit code 1. |
| trendkit | ci | 49627348309 | error: `cargo vet --locked` failed; the following packages need coverage: |
| type-kit | .github/workflows/ci.yml | 49367543839 | failed to get run log: log not found |
| typed-id | CI | 49665377770 | advisories FAILED, bans ok, licenses ok |
| uds-kit | CI | 49628095205 | advisories FAILED, bans ok, licenses ok |
| uring-http-kit | CI | 49143802946 | error[E0599]: no method named `asc_int_cursor` found for struct `BtreeConn` in the current scope |
| uring-kit | cargo in /. - Update #1801882108 | 50382671132 | updater / 2026/12/18 20:33:22 INFO <job_1801882108> Handled error whilst updating socket2: dependency_file_not_resolvable {message: "error: patch location `/hom |
| vane | ci | 50262227002 | test acme::mock_server_tests::full_issuance_against_mock ... FAILED |
| vat-return | docs | 49630643863 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| warploom | docs | 49838184801 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |
| warploom-game | Test | 49049653356 | Cache not found for input keys: cpm-Linux-4b7767e93e7e6c299e6a7547ebbd6059753dc1e2759e5536e8036b857014c961, cpm-Linux- |
| webauthn-kit | CI | 49665424749 | error: indexing may panic |
| ws-barbican | CI | 49634268127 | error: `cargo vet --locked` failed; the following packages need coverage: |
| ws-kit | docs | 49665450572 | FAIL: em-dash present (DOC-STYLE §1); first offenders: |

## Red list: action required, awaiting approval (35)

The workflow run is blocked until a human approves it, so no failed log exists. Cause for every row: approval required.

| Repo | Workflow | Run ID |
|---|---|---|
| a2l-parse | docs | 49834757992 |
| aperture-vault | CI | 49834466699 |
| app-error | CI | 49834453098 |
| book-kit | docs | 49834668648 |
| can-core | CI | 49834146591 |
| chisel-platform | docs | 49834782608 |
| clock-kit | CI | 49834816071 |
| color-kit | CI | 49834893519 |
| cuesheet-core | CI | 49834954687 |
| dbc-parse | CI | 49834508848 |
| fetch-kit | CI | 49833991002 |
| font-parse | CI | 49833923422 |
| font-shape | CI | 49834428450 |
| formula-lang | CI | 49834592910 |
| geo-kit | CI | 49834471459 |
| graceful | docs | 49834137389 |
| healthkit | CI | 49834508626 |
| hw-kit | ci | 49834888808 |
| id3-core | CI | 49834086563 |
| ledger-kit | CI | 49834449322 |
| leptos-capital-markers | docs | 49834512085 |
| leptos-leaflet | CI | 49834514553 |
| metrics-kit | CI | 49834489726 |
| model-router | docs | 49834378964 |
| mp4-core | docs | 49834173500 |
| outbox-kit | CI | 49834430131 |
| sheet-core | CI | 49833993319 |
| sheet-engine | CI | 49834582309 |
| sheet-xlsx | docs | 49834613225 |
| simd-tokenizer | CI | 49834866688 |
| tantivy-ext | docs | 49834831725 |
| ui-text-edit | docs | 49834203757 |
| webhookkit | CI | 49834779454 |
| wire-kit | CI | 49834845733 |
| worker-kit | docs | 49834024015 |

## Pending (3)

| Repo | Workflow | Run ID |
|---|---|---|
| alloc-suite | CI | 50432496071 |
| analytics-kit | CI | 50432418847 |
| os-core | CI | 50432452343 |

## No runs returned (12)

`1brc-rust`, `WyattAu`, `cargo-semver-checks`, `latex2e`, `luaotfload`, `mmo-server-challenge`, `pier`, `sensors_rpi_pico`, `standards-mcp`, `tauri`, `twelve-dollar-server-challenge`, `wry`

