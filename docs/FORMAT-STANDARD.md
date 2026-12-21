# Format standard (FM-1..FM-12)

Status: proposed 2026-12-21 · index row: `STANDARDS-INDEX.md` · oracle:
`No-oracle: selection policy over file formats; each adopted format's parser
validates its own files.`

The rule this standard encodes: **an artifact's format is chosen by its role,
and its extension states the format.** A file whose format cannot be named
from its name is a defect even when a parser guesses correctly.

## Scope

In scope: every file the estate writes, commits, or exchanges: durable state,
configuration the estate owns, documents, specifications, data exports, logs.

Out of scope: formats a third-party tool mandates inside its own tree
(GitHub Actions YAML, Ansible YAML, vendored code), wire protocols (owned by
their kits), and binary media assets.

## Format by role

| Role | Format | Authority |
|---|---|---|
| Durable runtime state | JSON in the estate.data envelope | `docs/data-envelope.md` |
| Human document | Markdown (`.md`) | DOC-STYLE |
| Specification | Markdown, `SPEC.md` | SPEC-CORE |
| Config the estate owns and parses | TOML | chezmoi data, Cargo |
| Config a tool owns | whatever the tool demands | never converted |
| Interchange between programs | JSON | one parser everywhere |
| Tabular export, small | CSV | universal |
| Tabular export, large or columnar | Parquet | typed and compressed |
| Log consumed by machines | line-delimited JSON | one record per line |
| Log read by humans | plain text | no parser |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| FM-1 | The extension matches the content: `.json` is JSON, TOML is `.toml`, and `.txt` never holds structured data. | REVIEW | a wrong extension is a wrong parser choice waiting to happen |
| FM-2 | YAML is never the format of durable state; it appears only where a consuming tool demands it (CI workflows, Ansible, `estate.yml`). | REVIEW | YAML's implicit typing turns values into other values |
| FM-3 | Durable state is always the envelope (`docs/data-envelope.md` rule 1); bare JSON, YAML, or TOML state is a defect. | GATE (loader validation) | `kind` and `ver` are what make a state file safe to load |
| FM-4 | One file per kind, named for the kind's purpose, never for a timestamp. | REVIEW | stable paths are what readers and backups address |
| FM-5 | Config the estate owns and parses itself is TOML, not a hand-rolled YAML schema. | REVIEW | comments and no implicit typing |
| FM-6 | Text files are UTF-8 without BOM, LF endings, with a final newline; `.gitattributes` enforces the checkout form. | GATE (git) | byte-identical diffs across hosts |
| FM-7 | A payload field names its unit (`timeout_ms`, `size_bytes`); money is integer minor units plus a currency code; timestamps are RFC3339 UTC at the boundary; ids are strings with a kind prefix. | REVIEW (NS-3, P11, P12) | numbers without units are the classic silent bug |
| FM-8 | Optional fields are omitted or documented as null, one convention per schema; no field means two things by its absence. | REVIEW | loaders must not guess |
| FM-9 | Maps in serialized payloads are sorted (data-envelope rule 5); arrays carry order only when order is meaningful. | GATE (datafmt) | equal state equals equal bytes |
| FM-10 | File names are lowercase kebab-case with no spaces; dates appear only in append-only records and dated reports. | REVIEW | addresses stay stable and sortable |
| FM-11 | A format change to a persisted kind is a `ver` bump with a migration next to its loader (data-envelope rule 3). | REVIEW | old readers must never misread new bytes |
| FM-12 | A newly adopted format names the parser dependency in the repo that reads it; no ad-hoc parsers. | REVIEW | one parser per format |

## Placement

Format is not placement, but the same artifacts are involved:

- Runtime state lives under the component's state directory
  (`docs/data-envelope.md` rule 7).
- Volatile compute state lives on `/fast`, never on the boot drive
  (`inv-target-hygiene`, registered in estate-registries EP-4).
- Nothing that must outlive a command is written to `/tmp`.

Placement already has an invariant home; this section points at it and does
not restate it (SM-1).

## Gate

Planned: `scripts/check-format.py`, a walker that flags structured files with
the wrong extension and state files without the envelope. Until it exists the
index row stays `declared`.
