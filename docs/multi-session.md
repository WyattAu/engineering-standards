# Multi-session safety

The dev tree is shared by many concurrent agent sessions. This month's
near-misses (a stash sweep of an uncommitted edit, a force-push rebase
collision, three sessions sharing one lockfile, foreign WIP in half a
dozen trees) were survived by discipline alone. These rules are the
discipline, written down and partially enforced.

## The rules

1. **Never `git add -A` or `git add .`.** Stage explicit paths only.
   A commit is a claim about what you did; a wildcard makes it a claim
   about what everyone did. Helper: `estate-commit` (below).

2. **Check `git status --porcelain` before touching any tree.** Foreign
   changes are someone else's work: stage around them, never revert,
   never stash them, never "clean up" their untracked files.

3. **Pre-staged files are a trap.** `git commit` includes whatever is
   already in the index, including another session's staged work.
   Before committing, run `git diff --cached --name-only` and compare
   against your own file list.

4. **Commit and push immediately after each verified unit.** An
   uncommitted edit in a shared tree has a half-life: the next
   session's stash or reset can swallow it (it happened: recovered
   only because a stash checkpoint had swept it in).

5. **Lockfiles are shared state.** A `Cargo.lock` edit can belong to
   three sessions at once. When committing a lock, inspect the diff:
   include only what your change needs; if the lock carries foreign
   resolution, either attribute it in the commit message or leave the
   lock to the owning session and say so.

6. **Stash etiquette.** `git stash` is a whole-tree operation: it
   captures foreign WIP too. Prefer targeted `git checkout -- <path>`
   or worktree isolation. If you must stash, pop it in the same
   session, and never `git stash clear`.

7. **Long builds are detached.** Verification over ~2 minutes runs
   detached with a log file (`setsid nohup ... > log 2>&1 &`), polled
   between other work, never as a blocking sleep in a turn (a restart
   kills the wait, not the job).

8. **One owner per worktree.** Worktrees are the isolation primitive:
   `git worktree add` for anything that rewrites history (rebase,
   filter, experiment), so the shared tree's index stays everyone's.

## Enforcement

- `estate-commit` (scripts/estate-commit.sh, on PATH via chezmoi):
  stages only the paths you name, prints the full staged set for
  review, and refuses to commit when the index holds anything you did
  not name (rule 3). `--allow-prestaged` overrides deliberately.
- `sys-check` reports repos with uncommitted WIP older than 48 hours
  (a stalled session's leftovers) as a warning.
- `git add -A` in agent instructions is a standing prohibition; the
  rule is repeated in every subagent brief that touches a shared tree.
