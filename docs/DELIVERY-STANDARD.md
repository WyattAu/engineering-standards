# Delivery standard (DL-1..DL-12)

Status: proposed 2026-12-21 · index row: `STANDARDS-INDEX.md` · oracle:
`No-oracle: process contract; evidence is REVIEW plus the gates it routes to.`

The rule this standard encodes: **every change follows one default cycle, and
the heavier pipelines are scale variants, never alternatives.** This document
routes; it does not restate the rules it points at (SM-1).

## The default cycle

| Stage | Output | Owner address |
|---|---|---|
| intent | one paragraph + acceptance criteria | DL-1, DL-2 |
| plan | steps, risks, one ledger row | plan ledger (global AGENTS.md) |
| red test | a test failing for the right reason | DL-3 |
| implement | the change | PATTERN-CORE, OMNI-CORE |
| verify | build, tests, lint, gates | DL-4, verification ladder |
| review | artifact against intent | DL-12 |
| commit | gated commit | COMMITS.md |

## Scale variants

| Scale | Pipeline | When |
|---|---|---|
| one change | default cycle | a single PR-sized change |
| one feature, defect, or refactor | `orch-*` pipeline | multi-phase change with review gates |
| one program | blueprint | spans multiple PRs or sessions |
| long-running | plan ledger | outlives one context window |

DL-7 makes the selection rule explicit; a variant never lowers the default
cycle's evidence.

## Rules

| Id | Rule | Evidence | Why |
|---|---|---|---|
| DL-1 | Every task states its DONE artifact before work starts; a turn ends with that artifact or with BLOCKED. | REVIEW | status reports are not deliverables |
| DL-2 | Acceptance criteria are written from the request; ambiguity is resolved with the user before implementation (CX-11). | REVIEW | a guessed requirement is confidently wrong |
| DL-3 | A behavior change lands with a test that failed before the change. | TEST | red then green is the only proof the test tests |
| DL-4 | Verification runs cheapest first: build, unit, integration, property, soak; each result is labelled with its confidence. | REVIEW | the ladder stops at the first falsifier |
| DL-5 | Blast radius selects the rigor tier (T1 light gates, T2 full suite plus dirty-machine testing, T3 asm/sanitizers/constraint tests), and the task states the classification. | REVIEW | the same rigor for every change is waste, not safety |
| DL-6 | Gates expected to run over two minutes run detached with a log; the wait is spent on the next queued item. | REVIEW | a blocking wait is a lost restart |
| DL-7 | The scale variants (table above) are selected by scale; they never replace the default cycle's evidence. | REVIEW | one process, many sizes |
| DL-8 | A commit lands only when the content-relevant gates are green; unrelated red gates are documented, not waited on. | GATE (CI) | blocking on flaky long-runners teaches bypass |
| DL-9 | Canon changes land with their projection rebuild in the same change (SC-11). | GATE (`build.sh --check`) | a stale projection lies about freshness |
| DL-10 | Work that may be lost to a flapping tree is committed and pushed before the turn ends, or the blocking reason is stated. | REVIEW | the tree flaps (inc-btrfs-invisible-windows) |
| DL-11 | A task that cannot finish reports BLOCKED with the exact unblock condition. | REVIEW | the next action is the handoff |
| DL-12 | Review asks whether the artifact satisfies the acceptance criteria, not whether the diff looks reasonable. | REVIEW | intent is the contract |
