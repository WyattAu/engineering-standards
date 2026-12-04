# Redundancy sweep method (M-14)

Status: current (2026-12-04). Describes `scripts/redundancy-sweep.py` as
landed with the clone-aware re-baseline. The 2026-12-04 run record is
`docs/redundancy-sweep-2026-12-04.md`; accepted duplication lives in that
doc's no-action register.

## What the sweep does

For every repo directory directly under the estate root (top-level
`.git` present), the sweep hashes every file under 5 MiB with sha256 and
groups the hashes. A duplicate group is any hash with 2 or more distinct
(identity, relative path) entries. Against a recorded baseline, hashes
not in the baseline fail the run; `--update-baseline` re-records.

## Exclusions

| Rule | Applies to | Purpose |
| --- | --- | --- |
| Directory set | `.git target node_modules vendor dist .turbo __pycache__ .venv venv .fleet-worktrees .lake .hypothesis` | build outputs, vendored Lean packages, hypothesis runtime DBs, IDE worktree mirrors |
| Name globs (fnmatch) | `Cargo.lock package-lock.json pnpm-lock.yaml uv.lock flake.lock *.bak` | lockfiles and editor backup copies; globs match the bare file name |
| Size | 0 bytes or over 5 MiB | empty files and bulk artifacts are not code redundancy |

## Clone-aware grouping

The November baseline flooded with same-repo duplicates: scratch clones
(`fresco-xbuild` origin = the local `fresco` path), driver clones
(`clawdius-driver`, `clawdius-maint` origin = `WyattAu/clawdius.git`),
gate/maintenance clones (`aileron-gate1`, `aileron-maint` origin =
`WyattAu/aileron`), and a tracking clone (`crawlkit-head`). Resolved as
follows:

1. Each repo reads `remote.origin.url` from its git config; linked
   worktrees (`.git` as a pointer file) resolve to the main repo's
   config.
2. The origin URL normalizes to a bare repo name (last path component,
   `.git` stripped; scp-style, https, and local paths all work).
3. Repo identity = that origin name when it matches another repo in the
   swept tree, else the repo's own name. Independent repos and
   foreign-origin forks keep their own name.
4. Files key on `(identity, relative path, hash)`, so a clone never
   contributes a second entry for bytes its canonical repo carries, and
   group paths report under the canonical repo's name.

Known edges: an origin-less snapshot repo keeps its own identity
(`fresco-phase3` duplicates `fresco` bytes and is a real finding until
absorbed or given an origin); `.clawdius` maintenance run logs stay in
scope (intra-repo runtime duplication, recorded as known noise in the
sweep docs rather than excluded).

## Baseline records

Baselines are estate.data v1 envelopes (kind
`engineering-standards.redundancy-baseline`) written by the script's own
`datafmt.save`. The canonical path is
`~/.local/share/estate/redundancy-baseline.json`. Superseded records are
renamed, never deleted: `redundancy-baseline-2026-11-29.json` (13,378
groups, pre-clone-aware method) and `redundancy-sweep-2026-12-04.json`
(13,548 groups, the first re-sweep) both remain for diffing.

## Runbook

1. Self-test: `python3 scripts/test-redundancy-sweep.py` (grouping,
   exclusions, clone collapse, envelope roundtrip).
2. Subset proof: run against a root of 2-3 symlinked repos with
   `--report` and a throwaway baseline; confirm the noise patterns
   (`*.bak`, `.lake`, `.hypothesis`, `.fleet-worktrees`, clone repo
   names) appear nowhere in the listing.
3. Full run: `--update-baseline` to re-record, then a plain run to
   confirm 0 NEW groups.
4. Review new groups against the no-action register in the latest
   sweep doc; anything not registered there is a work item, not noise.
