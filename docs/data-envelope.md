# The estate data envelope (estate.data v1)

Status: adopted 2026-11-25 · index row: `STANDARDS-INDEX.md` · oracle:
conformance tests beside the reference implementation
(`clawdius-core::datafmt`).

Every file a clawdius component writes as **durable runtime state**  - 
configs, caches, indexes, session stores, anything saved and read back
later  -  uses one self-describing JSON envelope. No bare payload blobs.

## The envelope

```json
{
  "fmt": "estate.data",
  "ver": 1,
  "kind": "<crate>.<purpose>",
  "updated_at": "RFC3339",
  "data": { }
}
```

## Normative rules

1. **Envelope, always.** Loaders reject files whose `fmt` is not
   `estate.data` (a file without the envelope is not estate data).
2. **`kind` is a namespaced identifier** (`<crate>.<purpose>`); loaders
   validate it  -  a file of one kind is never loaded as another,
   regardless of path.
3. **`ver` is the payload schema version.** Bump on breaking payload
   changes. Loaders reject versions newer than they know (never guess
   at a newer schema) and accept older ones (migrate in the consumer).
   The migration lives next to the loader and ships with a test.
4. **Atomic writes.** tmp file + rename; a crash never leaves a torn
   file.
5. **Deterministic serialization.** Payload maps use sorted keys
   (BTreeMap)  -  identical state serializes to identical bytes.
6. **Loud state loss.** A corrupt file starts empty, but logs the
   failure  -  state loss is never silent. The loader decides the
   fallback; the reader of the log decides whether it matters.
7. **One file per kind**, under the component's state directory
   (user-level: `~/.local/share/clawdius/`; repo-level: the repo's
   runtime dir, gitignored).

## Reference implementation

`clawdius-core`'s `datafmt` module (`save`/`load`, atomic, validating)
 -  the gateway chat-state is the migrated reference consumer.
Conformance tests live beside it (round-trip, kind mismatch,
non-envelope rejection, newer-version rejection, atomic write,
deterministic bytes).

## Enforcement

- The loader validates on every read (rules 1-3, 6)  -  conformance is
  not optional at read time.
- New state files without the envelope are review blockers.
- TODO(datafmt-lint): a walker that scans state directories for bare
  blobs and kind mismatches across all components at once.

## Versioning note

`estate.data v1` is the first envelope standard. When v2 ships, its
migrator lives next to `datafmt`'s loader with a round-trip test, and
this doc's `ver` semantics move with it.
