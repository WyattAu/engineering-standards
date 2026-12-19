# Dependency major-bump playbook

> **Status: PROPOSED (2026-12-19).** Companion to `dependency-response.md`
> (which handles upstream-driven events; this playbook handles
> estate-initiated major migrations). Worked example: the Dec 2026
> reqwest 0.12->0.13 + axum 0.7->0.8 unification campaign
> (35+ repos, 141+ manifests, zero committed regressions).

## When to run this

`scripts/check-dep-splits.py` (weekly, `dep-splits.timer`) reports a
family with more than one active major, or a kit needs a major the
estate hasn't converged on. One direction only: **forward, to the
newest major any estate repo already uses.**

## Procedure

1. **Inventory.** `grep -rlE '<dep>.*"<old>"' --include=Cargo.toml .`,
   group manifests by top-level repo (a workspace root counts once).
   Mark and exclude: codebase-copy checkouts (they inherit on merge),
   `workspace-hack` manifests (hakari owns them; regen after), vendored
   upstream forks.
2. **Pre-flight the breaking surface.** Read the changelog/migration
   guide for `<new>`; collect the known mechanical patterns (for
   reqwest 0.13 these were: `rustls-tls`->`rustls` feature rename,
   `query`/`form` now opt-in, `rustls-no-provider` rename, rustls
   `CryptoProvider` ambiguity with both ring and aws-lc in the graph).
3. **Fan out in waves.** One agent per 3-6 repos, independent target
   dirs per wave (`/fast/cargo-target-waveN`) to avoid the shared-dir
   build lock; sccache (shared redis) still dedups the compile work.
   Each wave's contract: bump -> `cargo check --all-targets` -> fix
   only what the migration requires -> `cargo nextest run` -> report
   file:line changes. Never commit; never touch pre-existing dirty
   files; skip-and-report pre-existing breakage.
4. **Sequence same-repo work.** Two agents must never edit one repo.
   Queue follow-up tasks to the repo's existing session instead.
5. **Ledger discipline.** A crash-proof ledger file (status table,
   evidence pointers, resume protocol) before the first dispatch; the
   campaign survived a 5-hour quota wall because of it.
6. **Verify before extending.** After each wave, re-verify on-disk
   state (grep pin counts, `git status` counts) before dispatching the
   next wave. Bumped-but-unverified is the worst state a repo can be
   in.
7. **Close out.** Per-repo commit summaries for review; hakari regen
   in every workspace with a `workspace-hack`; re-run
   `check-dep-splits.py` and record the new baseline in
   `STANDARDS-INDEX.md`; release any estate crate whose consumers
   pinned the old major (DS-5), then de-shim the consumers.

## Estate-specific patterns (reqwest 0.12 -> 0.13, Dec 2026)

| Pattern | Fix |
|---|---|
| Feature renames | `rustls-tls` -> `rustls`; `rustls-tls-no-provider` -> `rustls-no-provider`; `query`/`form` now opt-in |
| Provider ambiguity | dual rustls graphs panic on auto-detect; set an explicit `CryptoProvider` (kestrel `tls.rs:39`) |
| Upstream lag | estate crate published on the old major -> local helpers or `legacy` alias with DS-5 expiry (kestrel pending oauth-toolkit release) |
| Machine packaging | aws-lc-sys vs system OpenSSL mismatch -> `AWS_LC_SYS_USE_SYSTEM=0` per repo (workstation-only; CI unaffected) |
| hakari | regenerate after any feature-set flip; `cargo hakari verify` gates |
