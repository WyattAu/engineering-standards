# ABI standard (AB-1..AB-10)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** What the estate promises across compiled boundaries.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: boundary contract; AB-6 and AB-7 carry the executable halves (golden headers, smoke test).` |

## Scope and inventory (MEASURE, 2026-12-27)

`rg` across the estate tree, per project (forks and worktrees deduped):
`extern "C"` in 10 projects: pgrust 288 sites, cargo-semver-checks 26,
tao 22, pdfcraft 20, chisel-doc 20, twelve-dollar-server-challenge 18,
Tachyon 16, QuestHive (repr(C) 15), os-core, tokio-wasm.
`#[repr(C)]` follows the same distribution (pgrust 249). `#[no_mangle]`:
tachyon-head-wt 12, cargo-semver-checks 10, fresco 5, fidan 5.
`cbindgen`: **0 hits estate-wide**; no FFI crate commits a generated header
today. Command:

```sh
rg -l --type rust -g '!target' 'extern "C"' | sed 's|/.*||' | sort | uniq -c
```

## The rule this standard encodes

**The estate promises ABI only where a foreign ABI already exists, and then
it proves the promise with a committed artifact.** Rust-to-Rust stays
inside the workspace; the C ABI is a machine edge, not an interface style.

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| AB-1 | REFUSED: stable Rust dylib ABI between estate crates. Shared code is a workspace or path dependency; API stability is cargo-semver-checks' job (AP-3). | REVIEW | Rust has no stable ABI; the drift is silent and unrecoverable |
| AB-2 | The C ABI is used only where a foreign ABI exists: C libraries, plugin hosts, database extensions, OS interfaces, WASM. | REVIEW | an FFI boundary nobody crosses is pure liability |
| AB-3 | Cross-boundary structs are `#[repr(C)]` with fixed-width primitives; `usize`/`isize` never cross a boundary (pointer-width ambiguity, and 32 bits under wasm32). | REVIEW | layout surprises are silent corruption |
| AB-4 | Panics never unwind across an FFI edge: `catch_unwind` at the boundary or `panic = "abort"` declared for the crate, stated per edge. | REVIEW | unwinding across `extern "C"` is UB |
| AB-5 | Every exported function documents ownership: who allocates each argument and return, and the paired free function. | REVIEW | double-free and leak are the two classic FFI deaths |
| AB-6 | Every FFI crate commits its cbindgen-generated header as a golden file; a header diff fails the build. | GATE (planned; per crate) | today 0 crates have one; the header is the ABI contract |
| AB-7 | Every FFI crate ships a compile-and-link smoke test in the consumer language (C where nothing else exists). | TEST | a header that does not compile is decoration |
| AB-8 | Versioned FFI surfaces expose an ABI version (`fn plugin_abi_version() -> u32` or const) checked at load time. | TEST | a host and plugin built for different ABIs must refuse loudly |
| AB-9 | WASM boundaries: `usize` never crosses (AB-3 applies doubly); handles are `i32`/`i64`; the stable surface is WASI p1, the component model is frontier-tier (pilot + ADR). | REVIEW | io-lanes owns the lane; this owns the type map |
| AB-10 | IPC framing is not ABI: wire-kit owns versioned frames; this standard adds nothing there. | pointer (SM-1) | one concern, one home |

## Adopting

The inventory above is the adoption list: pgrust, Tachyon, QuestHive, and
fresco carry the real edges; they adopt AB-3..AB-8 first. `check-abi` tooling
(golden header diff + smoke runner) is the planned gate; the index row stays
`declared` until the first crate commits a header.
