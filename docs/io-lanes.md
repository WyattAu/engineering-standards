# IO lanes: wasm/WASI, io_uring, or both

Every estate crate belongs to one lane. Classify before designing, in
this order:

1. Needs threads, processes, signals, hardware or privileged kernel
   interfaces? **Native-only.** Do not add wasm legs.
2. Core is a kernel-IO loop (server, event loop, ring)? **io_uring** on
   Linux. Maximize the ring: completion-based ops, registered buffers,
   batched submission, no blocking calls in the loop.
3. IO sits behind a trait (`Engine`, `Transport`, `Driver`)? **Both.**
   One crate, one adapter per platform.
4. Otherwise (pure logic, stdio, clock, fs)? **wasm/WASI**, and natively
   usable for free.

## Hard rules

- A crate becomes "both" only by pushing IO behind a trait. Never cfg a
  kernel loop into a stub to claim wasm support.
- Server crates stay io_uring-only (vane, uring-http-kit's server,
  pgrust): their wasm story is the client/protocol side or nothing.
- wasm lane builds for both `wasm32-unknown-unknown` and
  `wasm32-wasip1`. WASI p1 gives fs/stdio/clock; sockets wait for WASI
  p2 or JS fetch/WebSocket.
- Entropy and clock are features, not assumptions: getrandom `wasm_js`
  plus its backend cfg, web-time for `Instant`.
- Crypto providers are target choices (ring native, pure-Rust provider
  on wasm); never fork the C library for wasm.
- Testing: build both wasm targets in CI; run wasm tests where a runner
  exists (Node via wasm-bindgen-test, wasmtime for WASI). Build-only
  claims are labelled as such.
- Reuse the estate substrate before writing IO code: uring-kit
  (`Engine`), exec-core (`Driver`), sql-kit/redis-kit (`Transport`),
  mcp-kit-core (MCP stdio).

## Evidence

The per-crate matrix and the io_uring ledger live in executor-kit
`docs/wasm-estate.md`; the lane decisions are exercised by
executor-kit's CI (both wasm targets plus Node and wasmtime runtime
tests).
