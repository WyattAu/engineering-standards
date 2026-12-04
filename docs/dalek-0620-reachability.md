# RUSTSEC-2026-0620 reachability: curve25519-dalek 4.1.3 in the WyattAu estate

Status: FINAL (analysis date 2026-12-04)
Verdict: NOT-REACHABLE
Decision: path (b) — dated ignore entries in the audit configs, no dalek-5 bump, no major release.
Owner: WyattAu estate ops. Expiry: 2027-03-04 (90 days).

## 1. Advisory summary

RUSTSEC-2026-0620 (`curve25519-dalek`, published 2026-11-29, patched >= 5.1.0).

Vulnerable surface: scalar multiplication in the **AVX-512 backend only** (`serial`, `fiat`, and AVX2 `simd` backends are unaffected). For version 4.0.0 to 4.1.3 the advisory precondition is BOTH of:

1. the crate is **compiled with nightly rustc** (4.x selects the backend at runtime; the AVX-512 selection path exists only on nightly), AND
2. the CPU **executing** the code has `avx512ifma` AND `avx512vl`.

Impact direction: on that backend, scalar multiplication with an **attacker-chosen Edwards or Ristretto point** may produce incorrect output. Per the advisory, `x25519-dalek` is **explicitly unaffected** (x-only multiplication is a different code path). `ed25519-dalek` may be affected only through the same backend, and the worst case is a **false negative**: a valid signature under an attacker-chosen public key appears invalid. That is a verification-availability failure, not a forgery vector.

Two additional facts matter for the decision:

- The fix is 5.1.0, not 5.0.x. A naive "bump to dalek 5" major release would still resolve as vulnerable unless the lockfile pins >= 5.1.0.
- Even on the vulnerable backend, the failure needs an attacker-chosen point, i.e. attacker-supplied public keys.

## 2. Estate usage map

Repos pulling curve25519-dalek 4.1.3 (from lockfiles, 2026-12-04):

| Repo | Chain to dalek | Direct API use |
|---|---|---|
| tokenkit | jsonwebtoken 11.0.0 -> ed25519-dalek 2.2.0 -> curve25519-dalek 4.1.3 | none |
| accessctl | jsonwebtoken 11.1.0 -> ed25519-dalek 2.2.0 -> curve25519-dalek 4.1.3 | none |
| aileron-maint | age 0.11.2 -> x25519-dalek 2.0.1 -> curve25519-dalek 4.1.3 | none |
| clawdius/ironclaw | ed25519-dalek chain (matrix/serenity vendor tree) | none |
| suture | ed25519-dalek chain | none |

clawdius also carries vendored dalek sources under `clawdius/vendor/`, but those vendor trees are dependency sources for vendored builds, not estate-authored crypto code. Out of scope for this verdict; noted for completeness.

No repo in the estate depends on curve25519-dalek, ed25519-dalek, or x25519-dalek directly; all pulls are transitive through `jsonwebtoken` and `age`.

## 3. API trace

Direct usage: `grep -rn "curve25519_dalek::" {tokenkit,accessctl,aileron-maint}/ --include="*.rs"` returns zero hits. No estate code touches Scalar, EdwardsPoint, RistrettoPoint, or MontgomeryPoint directly.

Indirect usage, by consumer:

- tokenkit: JWT sign/verify via `jsonwebtoken`. `src/service.rs:4` imports `DecodingKey, EncodingKey, decode, encode`; `src/service.rs:89,148,340,347,520` show verification keys are **PEM/DER public keys pinned per service entry and selected by `kid`** ("verify against that key only"). Keys are estate-owned, not attacker-chosen.
- accessctl: same `jsonwebtoken`/`ed25519-dalek` stack behind its optional tokenkit feature; first-party service tokens, per `deny.toml:11-15` (existing RSA/JWT-side-channel ignore rationale).
- aileron-maint: `age` file encryption, which uses x25519-dalek x-only multiplication. The advisory explicitly states this path is unaffected.

Backend selection evidence (the decisive check):

- aileron-maint pins `channel = "stable"` in `rust-toolchain.toml`. Stable compiles of 4.x use the serial/simd backend; runtime AVX-512 selection does not exist.
- tokenkit and accessctl have no nightly toolchain pin. The one nightly use is tokenkit `.github/workflows/ci.yml:24` (fuzz-smoke job needs nightly for cargo-fuzz). That job discards artifacts, and its ubuntu-latest runners (Cascade Lake Xeon) have AVX-512F/VL but **not** `avx512ifma`, so even those nightly builds cannot select the vulnerable backend.
- No `target-cpu=native`, `target_feature=+avx512*`, or `curve25519_dalek_backend` cfg appears anywhere in the three repos' build configs.
- Execution hosts: workstation i5-9400F (Coffee Lake, no AVX-512 at all), hosting01 R730 (Broadwell E5 v4, no IFMA), GH runners (no IFMA). The IFMA runtime precondition is unmeetable on every host the estate builds and runs on.

## 4. Verdict: NOT-REACHABLE

The vulnerable path requires nightly compilation AND an avx512ifma+avx512vl CPU at runtime AND an attacker-chosen point. The estate satisfies none of the three:

1. Production and CI release builds compile on stable (or on nightly only in an artifact-discarding fuzz job on non-IFMA runners), so the AVX-512 backend is never selected.
2. No estate host (x86 dev box, R730, GH runners) exposes avx512ifma, so even a nightly build would fall back to serial/simd at runtime.
3. Verification keys in the jsonwebtoken/ed25519-dalek path are kid-pinned estate keys, not attacker-chosen points; and the worst case there is a false-negative verification (availability), not forgery.

UNKNOWN residue, stated explicitly: the advisory links dalek issue 934 for backend-selection mechanics. The table above is decisive for the 4.x line (nightly-gated), and no estate build deviates from that. If a future host with Zen 4+/Ice Lake-SP silicon is added AND a crate starts compiling dalek on nightly with runtime selection, this verdict expires; the 90-day ignore expiry enforces re-check.

## 5. Consequence plan (path b: ignore entries)

### 5.1 accessctl: `deny.toml` (cargo-deny, advisories v2)

Inside the existing `[advisories] ignore = [...]` list, with its comment block:

```toml
ignore = [
    # RUSTSEC-2023-0071 + RUSTSEC-2026-0387: timing side channels in the
    # RSA/JWT stack pulled in by the optional `tokenkit` feature. Estate
    # usage is non-adversarial (first-party service tokens, no
    # unauthenticated callers of the RSA path). Tracked for upstream
    # remediation: pattern-standards adr/0001 evidence + SECURITY.md.
    "RUSTSEC-2023-0071",
    "RUSTSEC-2026-0387",
    # RUSTSEC-2026-0620: scalar-mult bug in the curve25519-dalek AVX-512
    # backend only. For 4.1.3 both preconditions (nightly compile AND
    # avx512ifma+avx512vl runtime CPU) are unmeetable in estate posture:
    # stable toolchains, no target_feature/native builds, and no IFMA-
    # capable host (i5-9400F / R730 Broadwell / GH Cascade Lake runners).
    # Reachability analysis: engineering-standards
    # docs/dalek-0620-reachability.md. Owner: WyattAu estate ops.
    # Expiry: 2027-03-04 (re-check on dalek >= 5.1.0 in lockfile, or any
    # new IFMA-capable host).
    "RUSTSEC-2026-0620",
]
```

### 5.2 aileron-maint: `.cargo/audit.toml` (string-form; this cargo-audit rejects map-form entries, so date/owner/expiry go in a comment)

Add to the existing `[advisories] ignore` list:

```toml
[advisories]
ignore = [
    # ... existing entries unchanged ...
    # RUSTSEC-2026-0620 (curve25519-dalek AVX-512 scalar mult): pulled
    # only via age 0.11.2 -> x25519-dalek 2.0.1, which the advisory
    # explicitly clears (x-only multiplication unaffected). Toolchain is
    # pinned stable (rust-toolchain.toml), so 4.x runtime AVX-512
    # selection cannot happen. Reachability analysis:
    # engineering-standards docs/dalek-0620-reachability.md.
    # Owner: WyattAu estate ops. Expiry: 2027-03-04.
    "RUSTSEC-2026-0620",
]
```

### 5.3 tokenkit and the wider estate

- tokenkit uses `cargo-vet` (`supply-chain/config.toml`), not an advisory ignore file. Its existing `[[exemptions.curve25519-dalek]]` entry says `version = "4.1.0"` while the lockfile resolves 4.1.3: pre-existing vet drift worth fixing in the same pass (bump the exemption to 4.1.3). cargo-vet has no date/owner field for exemptions; the reachability doc is the durable record.
- clawdius and suture resolve 4.1.3 transitively; same NOT-REACHABLE reasoning applies (stable toolchains, no IFMA hosts). Apply the same ignore entry with the same expiry when their audit gates flag it.

### 5.4 Re-check triggers (the 90-day clock buys time, not silence)

Expiry 2027-03-04, or immediately on any of:

- a lockfile bump to curve25519-dalek >= 5.0.0 (5.0.x is still affected; >= 5.1.0 clears),
- any build config introducing `target-cpu=native` or `+avx512ifma` on dalek-dependent crates,
- acquisition of a Zen 4+/Ice Lake-SP host that runs dalek-dependent estate binaries,
- jsonwebtoken or age changing their dalek usage to direct Edwards scalar mult with attacker-supplied keys.
