# Fuzzing standard (FZ-1..FZ-6)

> **Status: PROPOSED (v0.1.0, 2026-12-27).**
> **Version: v0.1.0.** Grounding: `STANDARDS-INDEX.md` measured 5/125
> checkouts with fuzz targets (2026-11-09); the estate ships untrusted-input
> parsers (wire-kit, dbc-parse, font-parse, formula-lang, json-envelope, osint
> capture decode) and PATTERN-CORE T1 makes "parse, don't validate" the
> baseline at every boundary.

| Field | Value |
|---|---|
| Owner | WyattAu/engineering-standards |
| Tiers | K (parser crates), S |
| Oracle | `No-oracle: requirement contract; the fuzz targets themselves are the executable half.` |

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| FZ-1 | A crate whose public API parses untrusted bytes or text ships a fuzz target (`cargo-fuzz`) named for the entry point it drives. | TEST | a parser without a fuzzer is a scheduled CVE |
| FZ-2 | Each target commits a seed corpus under `fuzz/corpus/` covering the formats the docs claim to accept. | REVIEW | an empty corpus fuzzes nothing |
| FZ-3 | Fuzz targets run in the deep lane (ADR-0036 scheduled sweeps), not on every PR; a target that has never run is declared, not gated. | GATE (deep lane) | same time-slicing as miri/kani |
| FZ-4 | A crash found by a fuzzer is an incident record (EP-5) plus a committed regression test before the fix lands. | TEST | the corpus entry alone is not a regression test |
| FZ-5 | Coverage-guided fuzzing replaces hand-written "hostile input" tables, which stay only as documentation of intent. | REVIEW | hand-picked hostility is the sample bias the fuzzer removes |
| FZ-6 | `-D warnings` in fuzz builds and `--sanitizer address` in the nightly sweep; a target that stops building fails the sweep. | GATE (deep lane) | a broken target is a silent hole |

## Adopting

First wave: the parser crates named in the grounding. The index row flips
from `none` to this standard at `declared`; it gates when the deep lane
carries fuzz for the whole first wave.
