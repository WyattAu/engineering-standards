# PITFALLS.md: recurring failure modes and their fixes

Every entry here was hit for real across the estate. Each one cost a red
build; the fix is the pattern to reuse. Add new entries at the top of the
"Toolchain and ecosystem" section.

## Toolchain and ecosystem

| Symptom | Cause | Fix |
|---|---|---|
| A performance campaign spends 30% of its sessions debugging its own rig and retracts two conclusions; the score doesn't move | **Conclusions ran ahead of instruments**: single-sample verdicts on a shared box, a rig binary predating the fix under test, a load generator saturating silently - each produced a confident wrong number that cost sessions to retract | Instrument before concluding: verify binary freshness (hash vs head) before any diagnostic, interleave comparison arms, exclude VOID runs mechanically, and state the noise floor with every claim (inc-diagnostic-stale-binary; CAMPAIGN-PROCEDURE CP-3/CP-5/CP-9) |
| A competitive entry optimizes for ten days while the winning architecture was public in the competitors' READMEs all along | **No recon phase**: the campaign started without mining the top entries' public artifacts; the effort amplified the wrong direction (same algorithms, wrong ownership model, 4x per-player cost) | P0 recon before the first commit: the prior names the dominant cost, the structural fix, and the competitors' measured per-unit costs; the architecture bet cites the prior (CAMPAIGN-PROCEDURE CP-1; ADR-0050) |
| A shell harness's variable assignments silently vanish and every exec runs with empty variables (the runs never happened) | `A && B && server &` - the trailing `&` backgrounds the **entire `&&` chain including the assignments**; the main shell never sees the variables | Assign with `;` separators before the backgrounded command; background only the server itself (inc-shell-backgrounds-assignments) |
| An uncommitted refactor vanishes mid-session (a file's edits split between surviving and lost, the recovery needs git checkout to the last commit) | The dev tree flaps: writes land in invisible windows and the content reverts per access; the binaries and the cargo target on the same flappy mount flap too | Commit per step (each step conformance-green before the next); verify every write with a grep after it; rebuild from a fresh clone of the pushed remote when the local state is suspect (CAMPAIGN-PROCEDURE CP-12; inc-diagnostic-stale-binary) |
| A performance campaign's effort ledger reconstructs to: 27% score lane, 30% debugging waste, 27% vote/breadth, 13% never-shipped experiment | **The activity-rank inversion**: the process optimized for activity (sessions run, methods cataloged, code committed) while the rank's metric didn't move; the enumeration of possibility (460 methods) substituted for identifying the one structural lever | The lever-first rule: the recon prior names the dominant cost and the structural fix; every session declares its lane and the score lane holds a declared minimum share while the cut is decided by score; the retro computes the waste share (CAMPAIGN-PROCEDURE CP-7; ADR-0057) |
|---|---|---|
| A brand-new CI workflow fails with `E0658: let expressions in this position are unstable` on code that builds green locally | The workflow copied a **stale action SHA pin** (with a version comment like `# 1.85.0`) from another repo's workflow; the SHA still exists but pins a rustc too old for current language features (let-chains need ≥1.88). Version comments on action SHAs rot silently | Copy action pins from `rust-kit.yml` (the CI-CORE canon), whose SHA tracks stable. Verify every new workflow with a `workflow_dispatch` run before trusting its schedule (inc-bench-ci-stale-toolchain-pin) |
| CI fails with `failed to load manifest for workspace member` or `patch location ... does not contain packages matching`, naming a path **outside** the checkout | The crate uses the estate sibling-checkout pattern: `[patch.crates-io]` entries or `path = "../../sibling"` dependencies resolve to a sibling repo the runner never fetched | Add explicit `git clone --depth 1` steps for each sibling at the exact expected relative location before any cargo command (inc-bench-ci-sibling-path-deps) |
| A deploy succeeds but the artifact is older than the source changes | `bun run build 2>&1 | tail -2 && deploy` - the pipeline's exit status is `tail`'s 0, so a failed build flows straight into the deploy | Never chain a deploy onto a piped build. Check `PIPESTATUS[0]`, capture to a file and test `$?`, or run the build unpiped (inc-piped-build-hides-exit) |
| Missing modules in `node_modules/.bun/...` (e.g. `Cannot find module .../shiki/dist/index.mjs`) after an install was interrupted | A killed `bun install` leaves the shared store partially extracted; `bun install --frozen-lockfile` does not repair a corrupted tree | `rm -rf node_modules` (monorepo root + affected apps) and reinstall; then rebuild. Do not trust per-app reinstall alone - the corruption lives in the root store |
| `cargo audit` counts N vulnerabilities but the same crates do not appear in `cargo tree -i` | Audit reads the whole lockfile, including **optional-dep packages behind features no default build enables** (and true orphans a re-resolve prunes); the lockfile-wide count is an upper bound | Classify reachability with `cargo tree --locked -i <pkg>` per package (use `--manifest-path`, never discard stderr) before prioritizing remediation; record both tiers (inc-advisory-reachability-two-tier) |

| `rust-lld: error: undefined symbol: PEM_write_bio_ECPrivateKey` (also `EC_KEY_get0_public_key`) while linking a crate that depends on `openssl` | Mixed crypto providers: `aws-lc-sys` builds its own static `libcrypto.a` and its `-L` comes before the system path, so `-lcrypto` resolves to aws-lc's library, which lacks OpenSSL's PEM/EC exports (verified 2026-12-14: system libcrypto has the symbol, aws-lc's does not) | Decide one provider per workspace: either drop the `aws-lc-rs` rustls provider (ring) so `aws-lc-sys` leaves the graph, or remove the `openssl`-using dependency. Link-order flags are a workaround, not a fix. |
| `openssl-sys` build aborts: "only compatible with OpenSSL (1.0.2 through 1.1.1, or 3) ... but a different version was found" with `version: 4_1_1` | The workstation runs **OpenSSL 4** (Arch upgraded 2026-12-01; `/usr/lib/libcrypto.so -> libcrypto.so.4`), which `openssl-sys` releases that predate 4.x reject. Same root family as the EC-symbol row | Prefer removing the openssl dependency (feature-gate it); otherwise pin a crate version whose `openssl-sys` understands `ossl400`, or build in a container with OpenSSL 3. Do not set `OPENSSL_DIR` to a 3.x prefix unless the headers match the library ABI. |

## Dependency automation

| Symptom | Cause | Fix |
|---|---|---|
| `Dependabot Updates` fails with `Unsupported bun.lock 'lockfileVersion' 2` | Dependabot's bun updater only understands lockfile v1 | Known upstream gap. Action bumps (the `github-actions` ecosystem) still work, so security updates flow; **package** updates must be applied by hand until Dependabot (or a Renovate `bun` manager) supports v2. Verify each major locally before landing it: that is the only review path left for package deps. |
|---|---|---|
| A toolchain job starts testing the wrong language version (e.g. `msrv` suddenly builds with a version that does not exist) | Dependabot reads `some/action@1.85.0` as an *action version* and bumps it to `@1.120.0` | Keep the version in an **input**, not the ref: `dtolnay/rust-toolchain@master` + `with: {toolchain: "1.85.0"}`. Dependabot has nothing to bump. |
| A SHA-pinned `dtolnay/rust-toolchain` step silently switches toolchain: a `# nightly 2026-12-15` comment floats to the newest nightly and locked deps stop compiling (webauthn-kit asn1-rs E0308, Dec 2026, fixed dc0a399; book-kit vet-reconcile same class) | The SHA-pin sweep kept the ref's meaning only as a comment. SHA pins discard the action's ref-as-selector rule, so the step falls back to the `toolchain` input default of whichever branch the pinned SHA came from (nightly branch HEAD → floating nightly; a dated `stable-YYYY-MM-DD` ref becomes floating stable) | Pass the selector explicitly on every SHA-pinned dtolnay step: `with: {toolchain: <original-ref>}` - dated nightlies keep their date, `stable` keeps the intended weekly float; only a plain version tag could safely live in the ref. `check-pin-consistency.py` fails a SHA-pinned dtolnay step that lacks the input. |
| `--frozen-lockfile` fails with "lockfile had changes, but lockfile is frozen" | A dependency was added to `package.json` without refreshing the lock | Always run the installer in the same commit as the manifest change; CI's frozen install is the gate that proves it. |
| A major bump lands and a gate explodes (e.g. knip crashing with `Cannot read properties of undefined`) | The new major of a *dev tool* is incompatible with the pinned *language* toolchain | Reproduce locally before merging a major; when the language toolchain itself is the blocker, pin the toolchain and add a documented dependabot `ignore` until upstream support lands (see TypeScript below). |


## Pipelines and scaffolding (loop 10)

| Symptom | Cause | Fix |
|---|---|---|
| `tar: Exiting with failure status` inside a CI step that "clearly pipes the archive in" | `git archive \| mkdir X && tar -x` binds as `(archive \| mkdir) && tar`: tar reads an empty stdin | Put the extraction target on its own line: `mkdir -p X` then `git archive HEAD \| tar -x -C X -f -` |
| The scaffold diff flags directories that "aren't in the repo" | The *working tree* carries untracked debris (`dist/`, `node_modules/`, `.venv/`); `copier copy` of a fresh clone does not | Compare against `git archive HEAD` (tracked content), not the working tree |



| Symptom | Cause | Fix |
|---|---|---|
| `reuse lint` passes on 9 repos and one extra file appears (`criterion.json`) | Benchmark reports land in the tree; REUSE covers `**` so it is fine, but scratch artifacts still belong in `.gitignore` | Keep the emitter output ignored; the REUSE manifest covers whatever is tracked |
| A pin script writes an unresolved placeholder into a workflow | The API hiccuped and the error body was treated as a SHA | **Never write a value that has not passed a full-SHA assertion**: assert `[0-9a-f]{40}` before substituting, and grep the tree for the failure marker afterwards |
| An e2e job is ~50% red with identical code | The browser install is a single unguarded CDN download | Move the install into the canonical e2e script with retry + fallback; CI runs the same script developers do |



| Symptom | Cause | Fix |
|---|---|---|
| The image-flavor container build 404s inside the `common-utils` feature (`E: Failed to fetch ... sudo_...deb`) | The feature apt-installs packages without refreshing the mirror index first, so a stale mirror fails the build | Drop the feature on `mcr.microsoft.com/devcontainers/base:*` images: the base image already contains common-utils. Less network, less flake, same capability |
| A workflow parse error CI-side while PyYAML validated the file locally | PyYAML silently allows duplicate mapping keys (last wins); GitHub Actions does not | Validate workflow YAML with a duplicate-key-rejecting loader: `yaml.safe_load` is not enough |
| Scratch clones vanish between sessions | `/tmp` is disposable; only pushed state survives | Re-clone from origin and continue: the repos are canonical. Never let unpushed work accumulate past one verified commit |

## Haskell / criterion (loop 4)

| Symptom | Cause | Fix |
|---|---|---|
| A benchmark reports ~4ns for a batch of 1,000 operations | The batch was a top-level CAF that was only *returned*, so every iteration after the first timed nothing | `nf f x`: criterion applies the argument per iteration. `nfIO`/`whnfIO` take a plain `IO` action and will happily measure a hoisted constant |
| `cabal test all` fails with `Cabal-7043` after adding a bench component | The new `criterion` dependency backtracks the solver's whole plan | `cabal build/test all --disable-benchmarks`; there is no `benchmarks:` field in `cabal.project` (that parse error is real) |
| A `.hi`/report JSON parse fails after a criterion upgrade | 1.6.x writes `["criterion", "<version>", [{reportAnalysis: {anMean: {estPoint}}, ...}]]`, not the older flat `mean` | Walk the report for mean-bearing nodes and understand both shapes (see `emit-criterion-bench.py`); keep the emitter as its own script so it is testable without GHC |
| A CI lint job fails on a file that "looks fine" | Each repo's own formatter config differs: OmniDotfiles runs `shfmt -i 4` over `scripts/` while the estate uses `-i 2` | Format with the *target repo's* setting, and check with it before pushing |



| Symptom | Cause | Fix |
|---|---|---|
| A gate ships in a permissive mode ("report, never fail") because the toolchain "can't" be deterministic | The reason was plausible, not measured - and wrong in all three cases (GHC `.hi`, firmware ELF, `tofu plan` all hashed identically) | Measure first, then choose the mode. If a permissive mode is ever needed, the evidence belongs in the ADR next to the claim |



| Symptom | Cause | Fix |
|---|---|---|
| A determinism script exists, is named in an ADR, and nothing runs it | It was written but never wired | A claim needs a verb *and* a job: `make repro` + the `repro` CI job. Wire it or delete it |
| `uv build` fails with `setuptools ... get_requires_for_build_sdist` in a uv workspace | A bare `uv build` tries to build the `package = false` root | `uv build --all-packages` (and exclude uv's own `.gitignore` from the out-dir) |
| A reproducibility check fails only on the *second* run, with a phantom "first run only" line | chezmoi's `run_once_` scripts print to **stdout**, which you captured | Redirect the tool's chatter (`>&2`) and point `HOME` at the scratch dir so the render is hermetic |
| `site-bytes` differs by hundreds of KB between machines | Pagefind (Starlight search) is generated via `npx`; without node on PATH the site is silently smaller | Measure where CI measures; say so in the baseline file header |



| Symptom | Cause | Fix |
|---|---|---|
| `cargo bench --workspace --benches -- <args>` fails with `Unrecognized option` | Cargo hands `--` args to **lib test harnesses** too, and libtest rejects criterion flags | Resolve bench targets from `cargo metadata --no-deps` and run `cargo bench -p <pkg> --bench <name> --` per target |
| `bench is not a function` in a vitest 5 `.bench.ts` | vitest 5 dropped the top-level `bench` DSL (no `bench` export at all) | Don't fight it: gate the metrics users feel (shipped bytes + build time) and keep the TSV contract for a later CodSpeed/mitata swap |
| A committed byte baseline is "regressed" by +251% on one machine only | Starlight generates its Pagefind search index through **npx**; a machine without node on PATH silently ships a smaller site | Record baselines from **CI** (the supported toolchain) and say so in the file header; the metric must measure the environment users actually get |
| A naive `+10% fails` perf gate flips red on identical code | Two identical consecutive Astro builds differed by **18% and 88%** wall-clock; CodSpeed measures a 7% gate at ~1% false positives on shared runners | Gate on **statistics + exactness**: z-test noise bands for microbenchmarks, exact byte budgets for sizes, `mode=info` (reported, never failing) for bare wall-clock |
| A 1-microsecond benchmark has ~120% relative variance | Single-call timing is dominated by timer and loop overhead | Batch the work inside the benchmark (1,000 iterations) so the mean is well above the noise |
| `shfmt -d` fails in CI after adding a script | The estate uses `-i 2`, but **OmniDotfiles lints `scripts/` with `-i 4`** | Format with the *target repo's* setting: `shfmt -w -i 2` everywhere except Dotfiles (`-i 4`) |
| `go test -bench=.` produces no output | The template ships no `Benchmark*` functions, and `-run=^$` skips tests | Ship a `*_bench_test.go` with batched benchmarks (`b.Loop()`, `b.ReportAllocs()`) as the gate's input |
| A CI matrix leg fails at `cabal update` with `403 ... hackage-mirror` | The Hackage mirror 403s intermittently; nothing to do with the code | Retry `cabal update` three times with a 15s backoff before failing the leg |


## Language toolchains

- **TypeScript 7 (native port) ships no programmatic compiler API.** Both
  `astro check` and knip's module resolution crash on it. Pin `typescript` to
  the newest `6.x` and add to `dependabot.yml`:
  ```yaml
  ignore:
    - dependency-name: typescript
      versions: [">=7.0.0"]
  ```
  with a comment linking the upstream tracking issue
  (https://github.com/withastro/roadmap/discussions/1321). Unpin the moment
  Astro exposes support.
- **`ghcup`/`elan` bootstrap beats action features** for language managers: the
  official installers are scriptable and never 401.
- **GHCR devcontainer features are not anonymous-safe.** Both
  `devcontainers-extra/features/nix:1` and `oven-sh/bun:1` returned 401/403 in
  practice. Install in `postCreateCommand` with the official script instead;
  CI then actually exercises the install.

## Docs publishing

- `mkdocs gh-deploy` pushes a `gh-pages` **branch**. When Pages is enabled with
  `build_type=workflow`, that push fails (`git push` exit 128): the two
  mechanisms conflict. Use the artifact flow like every other docs job:
  `mkdocs build --strict --site-dir site` → `actions/upload-pages-artifact` →
  `actions/deploy-pages`.

## Advisory jobs (the graduation pattern)

- Job-level `continue-on-error: true` keeps the **workflow run** conclusion
  green while the job still shows red. Read the run conclusion, not the job
  matrix, when auditing the estate.
- `zizmor` exits **14** when it finds anything; with `continue-on-error` the
  run stays green and the job is the signal. Findings are the report: don't
  `|| true` them away.
- New advisory jobs stay advisory for exactly one loop, then graduate to a
  blocking gate (see `LOOP.md`).


### Evaluating a tool is not the same as configuring it

Loop 8 rejected `ty` for "14 false positives" that were entirely missing `[tool.ty.environment]` config: the same version passes cleanly once configured. Before recording a tool as unfit, check its configuration surface: a rejection measured against a default config measures the defaults, not the tool. Any "X does not support Y" claim in an ADR must be re-checked with Y configured.


### copier renders only `*.jinja` -- every other file is a raw byte copy

`templates_suffix` defaults to `.jinja`; a file with Jinja syntax but no suffix is copied verbatim (loop 21). Consequences that each cost hours: (1) a static `.copier-answers.yml` never renders, so a baked `_commit` regresses every derived repo on every update; (2) untracking the answers file makes `copier update` delete it (the old-version diff reads the removal literally); (3) the update diff hard-excludes the answers path, so nothing heals it. The only correct pattern: ship `.copier-answers.yml.jinja` containing `{{ _copier_answers|to_nice_yaml -}}`. Verify any "copier does X automatically" assumption against the installed source before building on it.


### GITHUB_TOKEN can never write `.github/workflows/*`

The push error ("refusing to allow a GitHub App to create or update workflow") is a platform rule, not a permission problem: the workflows scope is denied to GITHUB_TOKEN by design, and `permissions: workflows:` is not a valid GITHUB_TOKEN key -- GitHub's dispatch parser rejects the file outright (loop 22 verified at both job and workflow level; both 422 with `Unexpected value 'workflows'`). If automation must modify workflow files, it needs a PAT (workflow scope) passed as a secret. Any bot design that assumes a permissions block can lift this is dead on arrival.


### A gate run with a weaker token is a lying gate

`estate-audit` was red for six consecutive runs: fourteen private repos reported as deleted, because CI's GITHUB_TOKEN is an installation token that cannot see them while a PAT can. The same manifest audited locally was clean. Absence is only evidence from a credential entitled to see the thing's absence -- and the check has to prove that entitlement positively, because a step missing its `env:` silently falls back to asserting absence. Corollary: a gate nobody looked at for six days is not a gate; check the history of any gate you inherit, not just its latest run.


### Reproducible is not the same as consistent

Loop 26: nine actions were pinned to two SHAs across the estate. Every pin was a real 40-hex commit, every workflow was green, and no gate objected -- yet the estate ran two major versions of its own checkout and CI behaved differently depending on which repo you looked at. Pin discipline answers "can I rebuild this?"; it does not answer "is everyone running the same thing?" Both questions need gates.


### An advisory finding nobody reads is a silent regression

Loop 28: `error[cache-poisoning]` had been live on OmniPython's main since the advisory security job shipped. The job was "working" -- it ran, it reported, it stayed advisory -- and the run conclusion was success because advisory meant non-blocking. An error-class finding can therefore live for weeks inside a green run. Read advisory output on a schedule (the same schedule that produces it), and treat an error-class finding as blocking regardless of the job's severity setting. Corollary from the same loop: a bot PR proposing a bump is a proposal, not a decision -- three of the four pending PRs this loop were closed with reasoning rather than merged.


### Read the layer before you fear the number

Loop 28 deferred `astral-sh/setup-uv` 7.6.0 -> 10.3.0 as "three majors of the resolver". Measured in loop 29: the action's default is `version: latest`, and the latest uv release is 0.13.0 -- the same version the lock (revision 5) is already validated against. The numbers belonged to the action wrapper; the resolver was never at risk. A deferral justified by a version number is not a measurement. Before escalating a bump, establish (a) which layer the number describes and (b) what the other layer is currently pinned at. The deferral procedure was right; the reasoning was not.


### A suppression that does not suppress is worse than no suppression

Loop 30 spent three rounds on zizmor's `# zizmor: ignore[...]` comment for the impostor-commit audit: wrong placement, then correct adjacency, still firing. The giveaway was not the syntax -- it was **identical finding counts across three consecutive pushes**, which meant my change had no effect rather than a partial one. Then `.zizmor.yml` appeared to fix it and did nothing, because zizmor-action does not discover a config file; it takes one as an input. Rules this loop earned: verify a suppression by *changing the number it suppresses*; a suppression that cannot be shown to work is an assumption; and a config that a tool does not read is not configuration. When a gate cannot be satisfied, demote it with the evidence -- do not leave it red and do not quietly green it.


### Hand-rolled YAML edits on shared infrastructure: use a rejecting loader or don't touch it

Loop 31 swept `persist-credentials: false` across the shared kit and inserted a second `with:` key next to checkouts that already had one. PyYAML accepted the file; GitHub's parser rejected it, so the kit failed to load and every consumer inherited the breakage. The estate wrote this pitfall down in loop 6 and it still happened -- because the check ran with a tolerating loader. Never trust `yaml.safe_load` alone for workflow files: parse with a duplicate-rejecting loader, assert the structural property you intended, and run zizmor locally before pushing. The kit file in particular is load-bearing for the whole estate.

## Shell/sweep scripting

- Never pass markdown containing backticks as a **double-quoted** shell
  argument: the backticks execute as command substitution and silently
  restructure your arguments. Use single quotes.
- A function called with an argument it doesn't reference still expands it if
  the heredoc names `$1`; verify generated YAML with a parser before pushing.
