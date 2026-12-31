# Signal standard (SIG-1..SIG-10)

Status: proposed 2026-12-31 · index row: `STANDARDS-INDEX.md` · oracle:
`per-REQ contract tests in consuming repos; e2e publish+replay script in
eventbusd scripts/verify-signal-plane.sh`

The rule this standard encodes: **a scraped record is an append-only,
source-attributed signal, not a final-state dump.** Scrapers may keep
whatever working set they want; the integration layer is a spool of
estate.data envelopes plus one bus event per completed batch, so any
service can subscribe without importing the producer.

## Scope

In scope: every scraper, crawler, sweep, and capture loop the estate
runs that writes records other services might consume (registries,
leads, SEO crawls, market capture, capability discovery, OSINT feeds).

Out of scope: the envelope itself (authority: `docs/data-envelope.md`),
the bus transport internals (authority: eventbusd), vertical scoring
lanes (signalkit velocity, argus feeds), and interactive MCP tool
responses.

## Reference implementations

| Piece | Reference | Evidence |
|---|---|---|
| Rust envelope save/load | `estate-data-kit` (extracted from the `clawdius-core::datafmt` reference) | round-trip + rejection tests beside it |
| Rust batch manifest + verify | `estate-data-kit::manifest` | `cargo test -p estate-data-kit manifest::` |
| Python envelope + spool + manifest + emit | `estate-data-py` (canonical module) | `pytest` in that repo |
| Producer wiring (batch event on completion) | reggap `scrapers/common/emit.py` | `make contract` |
| Bus transport | eventbusd | `cargo test` + e2e script |

## Normative requirements

### SIG-1 Envelope inheritance

Every persisted scrape artifact (spool file, manifest) carries the
estate.data v1 envelope with `fmt`, `ver`, `kind`, `updated_at`, and
`data`. Producers do not invent a second envelope shape.
Oracle: each producer's envelope tests (reggap `make contract`,
trade-tester datafmt tests, estate-data-py pytest).

### SIG-2 Spool contract

Raw records land in an append-only JSONL file (`<name>.jsonl`, one
JSON record per line, fsync per chunk). The sibling manifest
(`<name>.jsonl.manifest.json`) is written only after the JSONL is
complete and is written atomically (tmp + rename). A crashed run
leaves no adoptable batch. Consumers MUST refuse a JSONL whose
manifest is missing, kind-mismatched, or whose `sha256`/`records`
disagree with the file.
Oracle: reggap ingester refusal tests (`cargo test -p reggap-core
ingest::`), estate-data-py `verify` tests.

### SIG-3 Manifest payload schema

`kind` is `<source>.raw.manifest`; `data` carries, at minimum:
`file` (the spool filename), `records` (physical line count),
`sha256` (hex digest of the spool bytes), `as_of` (source data
vintage, RFC 3339), `producer` (repo or scraper name). Extra fields
are allowed; breaking changes bump `ver`.
Oracle: estate-data-py manifest schema tests; estate-data-kit
`manifest::` round-trip and mismatch tests.

### SIG-4 Topic grammar

One bus event per completed batch, on topic
`data.<source>.<record-kind>`, where `<source>` is the first segment
of the manifest `kind` (reggap.raw.manifest publishes on
`data.reggap.batch`). The event payload IS the manifest envelope;
attribution and integrity travel in the payload, not in headers.
Operational events keep their existing `hosting.*`/`sys.*` topics.
Oracle: eventbusd e2e script (publish `data.*`, wildcard replay);
reggap contract notify test.

### SIG-5 Emission is best-effort; the spool is the truth

A failed or absent bus never fails a scrape. The manifest on disk is
the durable record; recovery is republishing manifests not yet seen
on the bus (a sweep over spool directories), and eventbusd replay
serves consumers that were down. Producers log a failed POST loudly
(state loss is never silent) and exit zero.
Oracle: reggap contract test with an unreachable endpoint (exit
zero, loud log); estate-data-py notify retry-then-fail test.

### SIG-6 Normalize at the edge

Producers emit records in their normalized shape (field names,
taxonomy codes, country codes), never raw HTML or silo-internal
dumps. License and provenance for third-party data travel in the
payload (attribution is data, not documentation).
Oracle: producer record-shape tests (reggap
`test_record_shape_matches_rust_serde`).

### SIG-7 Volume tiers

Entity-level sources (a new lead, a new company, a new capability)
may emit per-record events. High-volume sources (page-level SEO
crawls, tick capture) emit batch events only; the spool files carry
the fine-grained records. A per-record event on a source that emits
more than ~1k events/day is a defect.
Oracle: declared; the sweep and reggap emit per-batch, crawlkit
emits per-run rollups (measured in their repos' tests).

### SIG-8 Subject identity

An entity referenced across sources is `(source, key)` where `key`
is the source-stable identifier (reggap `local_id`, `owner/repo`,
symbol). Consumers join on that pair; signalkit's `(kind, key)`
matches it. The vocabulary of `source` segments lives in the
estate-registries ontology.
Oracle: estate-registries ontology build (`./build.sh --check`);
signalkit subject tests unchanged.

### SIG-9 Retention

The bus is a delivery and replay surface, not the archive: eventbusd
prunes events older than `EVENTS_TTL_DAYS` (default 30) at startup
and hourly. Spool files plus their manifests are the archive; they
follow the normal dataset lifecycle (workstation `/fast`, NAS
mirror).
Oracle: eventbusd retention tests (`cargo test -p eventbusd
retention`).

### SIG-10 PII gate

Sources carrying personal data (named contacts, owner details) do
not emit records to the bus until the repo's data-protection review
names the bus as an authorized surface. Batch counts and entity
counts may flow; record payloads may not.
Oracle: declared; reggap (company registries, business entities) is
the named precedent that company-level registry data is in scope;
homebite-scraper lead records are the named hold.

## Producers (adopted at this standard's creation)

| Producer | Topic | Emits |
|---|---|---|
| reggap (11 registry scrapers) | `data.reggap.batch` | manifest per completed pull |
| fleet-capability-sweep | `data.fleet.capabilities` | manifest + event per sweep |
| crawlkit run/export | `data.crawlkit.run` | run rollup (pages, findings, score) |

Consumers subscribe with eventbusd wildcard replay
(`GET /events?topic=data.**`); argus, outreachkit, and dashboards
join without importing producer code.
