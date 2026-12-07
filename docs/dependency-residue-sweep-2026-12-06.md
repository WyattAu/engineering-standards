# Second-wave dependency-residue sweep (adv2)

Task: fix UPGRADE-class advisory residue in 14 repos. Per repo: deny check → targeted update --precise → documented ignores → deny clean → test → selective stage Cargo.lock+deny.toml → commit `fix: dependency residue sweep (RUSTSEC wave, targeted updates + documented ignores)` → push → CI watch once.

## Repo status
| repo | status | notes |
|------|--------|-------|
| blobkit | ✅ DONE afdb87c | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1, ctutils=0.4.9, rustls=0.23.48, rustls-webpki=0.103.17, url=2.5.9, webpki-root-certs=1.0.12, rustls-platform-verifier=0.7.1, aws-sigv4=1.6.6(→crypto-bigint 0.7.12, p256 0.14); ignores: 0543 chrono, 0542 humantime, 0441 pin-utils; deny OK; tests --all-features OK; fmt OK. CI: deny=success. QUALITY VET/CHECK/FEATURES-MATRIX/FEATURE-COMPAT PRE-EXISTING RED on main (gitignored Cargo.lock vs --locked)  -  OWNER ESCALATION. Cargo.lock gitignored here → only deny.toml committed. NOTE: plain `cargo test` (no --all-features) fails coverage_gates test missing cfg gate  -  pre-existing test bug. |
| breaker | ✅ DONE d71c1e6 | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1; ignores: 0441 pin-utils (via tokio chain); deny OK; tests OK; fmt OK; CI watch bg. Foreign lock bump (own 2.0.2) was stale-lock sync  -  included. |
| media-kit | ✅ DONE 79d482e | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1; ignores: RUSTSEC-2024-0436 paste (unmaintained, via image→ravif→rav1e proc-macro only); deny OK; tests OK; fmt OK; CI watch bg. |
| shm-rings | ✅ DONE 68446d4 | updates: serde_json=1.0.157, pin-project-lite=0.2.19; ignores: 0441 pin-utils (via loom dev-dep only); deny OK; tests OK; fmt OK; CI watch bg. |
| actor-kit | ✅ DONE 9180a9c | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1; ignores: 0441 pin-utils (via loom dev-dep); deny OK; tests OK; fmt OK; CI watch bg. Foreign lock bump (own 0.2.7) stale-lock sync  -  included. |
| ws-kit | ✅ DONE 2cf4fd4 | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1, url=2.5.9; ignores: 0441 pin-utils (via loom dev-dep); deny OK; tests OK; fmt OK; CI watch bg. |
| cas-kit | ✅ DONE dcedb49 | updates: serde_json=1.0.157, pin-project-lite=0.2.19, tokio=1.54.1, zstd=0.13.4, zstd-safe=7.4.2, zstd-sys=2.2.0; NO ignores needed; deny OK; tests OK; fmt OK; CI watch bg. |
| delta-kit | ✅ DONE 3ccb0ea | updates: serde_json=1.0.157, pin-project-lite=0.2.19, zstd=0.13.4, zstd-safe=7.4.2, zstd-sys=2.2.0; NO ignores needed; deny OK; tests OK; fmt OK; CI watch bg. |
| ratelimit | ✅ DONE d724c61 | updates: rustls=0.23.48, rustls-webpki=0.103.17, tokio=1.54.1, url=2.5.9, serde_json=1.0.157, pin-project-lite=0.2.19 + rusqlite 0.31→0.41 (libsqlite3-sys 0.39.1, RUSTSEC-2026-0459 SQLite CVE) with minimal i64 boundary fix in src/sqlite.rs (u64 ToSql/FromSql removed upstream); NO ignores; deny OK; tests --all-features OK; clippy clean; fmt OK; CI watch bg. |
| salting | ✅ DONE 47155a5 | updates: serde_json=1.0.157, pin-project-lite=0.2.19, ctutils=0.4.9 (fixes 0385); NO ignores; deny OK; tests OK; fmt OK; CI watch bg. Foreign lock bump (own 2.0.1) stale-lock sync  -  included. |
| sieve-kit | ✅ DONE c7d198c | updates: serde_json=1.0.157, pin-project-lite=0.2.19; NO ignores; deny OK; tests OK; fmt OK; CI watch bg. |
| clawdius | ✅ DONE branch fix/dep-residue-adv2 c536654, PR #169 | serde_json 1.0.154→1.0.157, Cargo.lock only; staged around in-flight PR #167 (fix/cleartext-hygiene, other agent). deny OK on main-based branch. NOTE: main is red at HEAD  -  cli_tests.rs 3×E0308 (PR #167 fixes) + openssl link failure is local-env only; fmt diffs pre-existing (local rustfmt newer than CI toolchain). Checkout restored to fix/cleartext-hygiene. CI watch bg. |
| simd-tokenizer | ✅ DONE b4c83f1 | updates: serde_json=1.0.157, pin-project-lite=0.2.19; NO ignores; deny OK; tests OK; fmt OK; CI watch bg. |

## CI attribution (final)
- Deny job GREEN on every repo (sweep objective met). Remaining reds all pre-existing:
- vet lane red fleet-wide (coverage refresh pending; parent SHAs already red  -  simd-tokenizer parent failed on its own crate's coverage; my serde_json=1.0.157 / pin-project-lite=0.2.19 add new entries needing coverage). Affects: simd-tokenizer, shm-rings, actor-kit, ws-kit, cas-kit, delta-kit, ratelimit, salting, sieve-kit, breaker, blobkit(structural variant).
- blobkit: vet/check/features-matrix/feature-compat fail on `--locked` vs gitignored Cargo.lock  -  structural.
- ws-kit: + quality/clippy red pre-existing. breaker: + perf-gate/clippy/feature-compat red pre-existing.
- fresco-xbuild: no GitHub CI (origin = local fresco repo; commit add1522 = fresco main tip). Examples play_cpal + a11y_smoke broken at HEAD (E0425/E0432)  -  pre-existing, owner escalation.
- clawdius: main red at HEAD  -  cli_tests.rs 3×E0308 (in-flight PR #167 fixes it); release.yml red; my branch = main+lock bump only, PR #169.
- media-kit: entire CI green.

## Owner-escalation list (NO fix AND not safely ignorable): NONE.
All no-fix findings (chrono, humantime, pin-utils, ttf-parser, paste) are unmaintained-crate advisories documented-ignored per estate pattern with expiry 2027-03-04. All vulnerability/unsound findings fixed by targeted update (crypto-bigint via aws-sigv4 1.6.6; libsqlite3-sys via rusqlite 0.41; zstd trio via zstd 0.13.4/zstd-safe 7.4.2/zstd-sys 2.2.0).
