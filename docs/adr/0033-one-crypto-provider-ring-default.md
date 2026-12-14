# 0033: one crypto provider per workspace; ring is the estate rustls default

- **Status**: Proposed
- **Date**: 2026-12-14
- **Deciders**: Wyatt Au (pending)
- **Relates to**: PITFALLS.md (mixed crypto providers; OpenSSL 4), ADR-0030

## Context

On 2026-12-14 three separate link/build failures in the estate traced to
the same cause: several crypto implementations coexisting in one build
graph. EvergreenShims linked `aws-lc-sys`'s static `libcrypto.a` ahead of
the system OpenSSL and lost `PEM_write_bio_ECPrivateKey` (aws-lc does not
export it; verified by `nm`). aether-core's `openssl-sys` aborted because
the workstation now runs OpenSSL 4.1.1 (Arch, 2026-12-01) which older
`openssl-sys` releases reject. Meanwhile rustls defaulted to `aws-lc-rs`
through the AWS SDK while a second rustls major still pulled `ring`.

## Decision

A workspace links at most one crypto provider stack. Where rustls is
used, the default provider is **ring** (`rustls = { default-features =
false, features = ["ring", "std", "tls12"] }`), not aws-lc-rs:

- ring has no C-library collision surface: it does not install a
  `libcrypto.a` that can shadow the system OpenSSL;
- it builds faster on the 32-thread host and the CI runners;
- the estate has no FIPS requirement recorded anywhere in estate.yml,
  which is aws-lc-rs's main differentiator.

OpenSSL remains allowed only where a dependency requires it, and that
dependency is feature-gated out of the default build when possible
(EvergreenShims `acme` feature is the reference). cargo-deny cannot
express "not both openssl and aws-lc"; the rule is enforced by review and
by the PITFALLS.md recipe, with `deny.toml` comments pointing here.

## Consequences

- Derived repos get the ring pin in the Rust template's documentation;
  a crate that needs aws-lc (FIPS) records an exception in its AGENTS.md.
- OpenSSL 4 on the workstation no longer blocks builds whose default
  graph avoids openssl; repos that must use it pin an `openssl-sys` that
  understands `ossl400` or build in a container.
- Rejected: keeping aws-lc as default. It is rustls's own default, but it
  is the provider that can shadow the system libcrypto, and the collision
  cost (three broken repos in one day) outweighs the FIPS option nobody
  currently needs.
