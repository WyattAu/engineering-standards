# 0031: kit release cadence: frozen major, rolling within it

- **Status**: Accepted (2026-12-31): ratified by operator instruction in the centralization implementation session
- **Date**: 2026-12-13
- **Deciders**: Wyatt Au (operator instruction, 2026-12-31 session)
- **Relates to**: CI-CORE.md C2, ADR-0030, `check-pin-consistency.py`

## Context

CI-CORE C2 pins kit reusable workflows to `kit-v<major>` tags. The tag
`kit-v1` exists (2026-12-13), but nothing says when it moves. Two hazards:
a tag that silently follows `main` recreates the mutable-ref problem it
was meant to remove; a tag that never moves strands 200 callers on old
kit behaviour, which is how OmniRust-template ended up on `8ecafe8` for
months.

## Decision

`kit-v<major>` is a frozen contract: it moves only for changes that are
backwards compatible for every caller (new optional inputs, fixes inside
existing jobs). Input removals, renames, or changed defaults create
`kit-v<major+1>`, and callers migrate explicitly. Within a major, callers
may also pin the exact SHA behind a release for reproducibility; the
Dependabot `github-actions` group proposes SHA bumps, and
`check-pin-consistency.py` still enforces one SHA per action per repo.
Every move of the tag gets a CHANGELOG entry naming the workflows
changed.

## Consequences

- Callers cannot be silently broken by a kit edit; a breaking edit must
  declare a new major.
- The tag is not self-updating: an operator moves it deliberately, so
  kit fixes need a release step, not just a merge.
- Rejected option: rolling tag (re-pin on every kit change). It keeps
  everyone current but makes "which behaviour did this PR run against"
  unanswerable, and a bad kit change hits all 200 callers at once.
- Rejected option: exact-SHA pinning only. Loop 26 showed pins drift into
  10 different SHAs without a human-readable target; the major tag is the
  target the SHA hangs off.
