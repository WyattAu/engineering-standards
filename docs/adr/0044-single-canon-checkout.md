# 0044: One canon checkout per canon, at the ghq root

- **Status**: Accepted (2026-12-17, operator approval "proceed all, i approve")
- **Date**: 2026-12-15
- **Deciders**: Wyatt Au, 2026-12-17
- **Relates to**: EP-6 (term-in-two-homes is a defect), EP-7 (meta-graph as estate-fact source, ADR-0042), fleet-rules (dev-tree flapping), inc-zone-move-ip-purge-incomplete

## Context

Canon repos are checked out more than once on this workstation. The
discovered instance: `spec-standards` existed at the ghq root
(`~/dev/src/github.com/WyattAu/spec-standards`) **and** at a second home
(`~/dev/src/spec-standards`). `standards-dist/build.sh` pins projections
from the second home (`SPEC_CANON=${SPEC_CANON:-$HOME/dev/src/spec-standards}`)
but verifies against `ls-remote origin/main` — so the second home sat at
`23ea909` while origin was at `d5ac884`, and `build.sh --check` reported
STALE (SC-11) even after a correct rebuild flow. The drift was invisible
until a gate compared the copies (2026-12-15).

This is the same failure class recorded for instructions and configs
(EP-6: a term stated in two homes is a defect; the zone-B IP purge
incomplete sweep, inc-zone-move-ip-purge-incomplete), one layer down:
*the checkout itself is the duplicated state*. The dev tree additionally
flaps (btrfs invisible windows), so a stale second home may also be an
invisible one.

## Options considered

1. **One checkout per canon, at the ghq root; tooling points there**
   (recommended): every canon lives at exactly
   `~/dev/src/github.com/WyattAu/<name>`; consumers (build.sh defaults,
   MCP servers, skills, instructions) reference the ghq path. Second
   homes are deleted, not kept in sync.
2. **Keep second homes, add freshness gates to each**: more gates, more
   drift surface, and each gate is another thing that can silently stop
   running.
3. **Status quo** (rejected): three same-day incidents in this class
   (zone-B IP, spec pin, pika mount) each cost a debugging session; the
   class is now measured, not hypothetical.

## Decision (proposed)

1. `standards-dist/build.sh` changes `SPEC_CANON` default to
   `~/dev/src/github.com/WyattAu/spec-standards` (ENV override preserved).
2. Audit all canon-consuming tooling for non-ghq canon paths
   (`grep -rn "dev/src/[a-z-]*standards\|dev/src/standards" ~/.local/share/
   ~/.config/opencode/ ~/dev/src/github.com/WyattAu/*/build.sh` and
   equivalents); re-point to ghq paths.
3. `~/dev/src/spec-standards` is archived (moved aside, then deleted after
   one clean week) — deletion, not symlink: a symlink recreates a second
   name for the same data without a gate.
4. New canons are cloned only at the ghq root; the registries meta-graph
   (ADR-0042) records the one path per canon.

## Consequences

The duplicated-checkout drift class closes mechanically: with one home
per canon, `git pull` at the ghq path is the only refresh action, and
every `--check` gate compares against the same bytes. Cost: any tooling
hard-coded to second homes breaks visibly at migration (acceptable —
that is the drift surfacing, which is the point). The meta-graph remains
the authoritative *index*; the ghq checkout remains the authoritative
*bytes*.
