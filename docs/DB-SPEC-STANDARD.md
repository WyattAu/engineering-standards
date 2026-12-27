# Database specification standard (DB-1..DB-8)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: the substrate exists (sql-kit as the
> Transport, ledger-pg for the ledger, pgrust and pgrcolumnar as Postgres
> implementations: 288 extern "C" sites inventoried in ABI-STANDARD);
> NS-3/NS-4 and P41 already own the hardest data rules.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | all |
| Oracle | `No-oracle: specification contract; migrations and schema tests are the executable halves.` |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| DB-1 | A schema is specified as versioned, ordered SQL migrations in the owning repo; the live schema is reproducible from zero by replaying them. | TEST | schema drift between environments is the classic production ghost |
| DB-2 | Schema invariants (what must always be true) live in a truth table in the repo's spec (SPEC-CORE §3), each row citing the constraint that enforces it. | REVIEW | invariants enforced only in app code rot silently |
| DB-3 | Correctness lives in the schema first: CHECK, FK, NOT NULL, UNIQUE before app-side validation (T1: parse, don't validate, at the storage boundary). | REVIEW | the database is the last line that cannot be bypassed |
| DB-4 | Multi-tenant data carries row-level security (P41); a tenant column without RLS is a finding. | GATE (review vs N10) | one missing WHERE clause is a cross-tenant leak |
| DB-5 | Money columns are integer minor units at an explicit scale; floats never store money (NS-3). | REVIEW | the classic silent rounding bug, banned twice |
| DB-6 | Migrations are expand-contract: add new, backfill, switch, remove old; destructive steps ship only after the switch is verified. | REVIEW | down-migrations of live data are not reversible |
| DB-7 | Indexes exist for measured queries (MEASURE: EXPLAIN before the index); speculative indexes are refused. | MEASURE | every index taxes every write |
| DB-8 | Access goes through sql-kit's Transport; ad-hoc client connections outside the kit are refused (io-lanes substrate rule). | REVIEW | one connection path, one place for auth, pooling, and observability |

## Store selection (where data lives, beyond spreadsheets)

| Data | Store | Authority |
|---|---|---|
| runtime state | estate.data envelope files | `docs/data-envelope.md` |
| relational, service-grade | Postgres via `ledger-pg`/`pgrust` | this standard |
| single-file relational, local | SQLite (embedded, no server) | REVIEW per repo |
| columnar analytics, large | Parquet | FORMAT-STANDARD |
| tabular export, small | CSV | FORMAT-STANDARD |
| hot interning/counters | kit substrate (shm-rings, cas-kit) | io-lanes |

FORMAT-STANDARD owns file formats; this table only routes to the store.
