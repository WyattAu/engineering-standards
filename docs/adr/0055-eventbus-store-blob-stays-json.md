# 0055: eventbus store blob stays JSON; binary store formats require typed payloads

- **Status**: Proposed
- **Date**: 2026-12-28
- **Deciders**: Wyatt Au (decided in session; ratification pending)
- **Relates to**: NS-24 (serialization determinism), MEASUREMENT-STANDARD
  (MS-1..13), eventbusd `docs/serialization-notes.md` (DD10 evidence,
  commit 7947eef), ROADMAP-QUANT decision queue

## Context

The fleet-wide performance audit queued a serialization-policy decision
for the event bus. DD10 measured the real publish/replay paths
(eventbusd `benches/serialization.rs`, release profile, median of 101
batches x 256 ops, 294 B payload / 398 B JSON blob):

| format | envelope | op | ns/event | bytes/event |
|---|---|---|---|---|
| serde_json | Value (today) | encode | 486 | 398 |
| serde_json | Value (today) | decode | 2051 | 398 |
| bincode 2 | Value (today) | encode | 412 | 285 |
| bincode 2 | Value (today) | decode | FAILED | 285 |
| bincode 2 | typed twin | encode | 239 | 178 |
| bincode 2 | typed twin | decode | 390 | 178 |
| raw passthrough | Value | memcpy | 12 | 398 |

The measured blocker: `serde_json::Value` deserializes via
`deserialize_any`, which non-self-describing formats (bincode, rkyv)
do not support (`Serde(AnyNotSupported)`). This is measured, not
assumed. Serialization is also noise at current scale: worst case
~2 us/event decode vs 95-218 ms per store batch (K4 store-API
measurement).

## Decision

1. **JSON at the API boundary is correct.** The HTTP contract is JSON,
   the payload type is untyped `Value`, and axum parses it once. Do
   not change.
2. **The store blob stays JSON.** A bincode swap is not a drop-in
   (measured decode failure on the actual payload type) and would
   save nothing measurable today.
3. **Gate for revisiting**: a store format change is allowed only
   after payloads become typed (an event enum), and only if the store
   decode path shows up in the profile. Typed payloads + bincode is a
   measured 55% bytes / 5.3x decode win when that gate opens. For
   untyped payloads that must stay untyped, CBOR is the only binary
   candidate that can decode `Value` (self-describing).
4. **Zero-copy note**: the raw passthrough floor (12 ns/event) shows
   the only larger win is zero-copy passthrough, not a format swap;
   that path is a store-layer redesign, out of scope here.

## Consequences

- No code change lands in eventbusd/eventbus-kit from this ADR; the
  policy records why the current shape is kept (evidence-based
  negative adoption, per the audit's adopt-only-measured-wins rule).
- The decision queue entry for serialization policy closes with a
  pointer to this ADR and DD10's notes.
- The typed-payload gate is written down before anyone reaches for
  bincode: future "make the store faster" work starts at typing the
  envelope, not at swapping the format.
