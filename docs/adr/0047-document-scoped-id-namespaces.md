# 0047: requirement-id namespaces are document-scoped

- **Status**: Proposed
- **Date**: 2026-12-21
- **Deciders**: Wyatt Au (agent-drafted; ratification pending)
- **Relates to**: STANDARDS-MODEL SM-8, `DESIGN.md` (DS-1..DS-19),
  `docs/DEPS-STANDARD.md` (DS-1..DS-6), `STANDARDS-INDEX.md`

## Context

`DS` is used as the requirement prefix by two standards: `DESIGN.md`
(DS-1..DS-19) and `docs/DEPS-STANDARD.md` (DS-1..DS-6). A bare `DS-3` is
ambiguous. Renaming either family would churn citations across repos, skills,
and incident records for no semantic gain. SM-8 already prescribes citation by
document-prefixed id (`DESIGN DS-3`, `SPEC-CORE SC-6`).

## Decision

Requirement-id namespaces are document-scoped, not estate-wide. An id is
always cited with its document prefix per SM-8; a bare id in prose is
ambiguous and is qualified when the text is edited. No rename. New standards
pick a prefix not already present in `STANDARDS-INDEX.md`, and the index is the
namespace registry.

## Consequences

- Existing citations stay valid; nothing is renamed for cosmetics.
- Reviewers reject bare-id citations where two documents share a prefix.
- The index doubles as the namespace registry with no new file.

## Alternatives

- Rename DESIGN ids to DSN-*. Rejected: cross-repo churn, no semantic gain.
- Rename DEPS ids. Rejected for the same reason.
