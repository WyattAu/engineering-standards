# CONSTRAINTS

First adopter of the constraints standard (CN-1..CN-12); this file is the
shape other repos copy.

## Adopted canons

- `spec-standards`@e6129b0 (SPEC-CORE v1.2.0, SC-12 roadmap rule included)
- `context-standards`@a31c1e5 (CONTEXT-CORE with §4 estate-registries row)
- `standards`@2cd78a2 (STANDARDS-CORE v0.2.0; voice-lint seeded)

## Invariants

- `INV-1` No em-dash in any Markdown file. check: `grep -rn "$(printf '\342\200\224')" --include='*.md' .` must be empty (DOC-STYLE §1).
- `INV-2` Shell scripts parse and Python scripts compile. check: `bash -n scripts/*.sh && python3 -m py_compile scripts/*.py scripts/tests/*.py` must pass.
- `INV-3` The standards index cites only files that exist, and its totals match its rows. check: `python3 scripts/check-standards-index.py` exits 0.
- `INV-4` Gate scripts carry seeded-violation tests where fixtures are offline-runnable. check: `bash scripts/tests/test-check-standards-index.sh && python3 scripts/tests/test-release-gate.py` exits 0.

## Forbidden

- `FORBIDDEN-1` CI-only gate steps: CI runs exactly `scripts/*` (OMNI-CORE 1). check: `review:` a workflow change that inlines gate logic is rejected.
- `FORBIDDEN-2` Hand-edited projections (SC-11): skills/ and llms.txt projections rebuild from canon, never patched in place. check: `review:` any diff to a build product without its canon commit.
- `FORBIDDEN-3` `git push --no-verify` (bypasses the repo-lease gate). check: `review:` the lease hook stays installed; bypasses are recorded as incidents, never routine.

## Open canon flaws

- [SimpleInfrastructureStack#263](https://github.com/WyattAu/SimpleInfrastructureStack/issues/263): repo-lease is load-bearing but not chezmoi-managed (filed under SM-12/CN-11; fix lands in the dotfiles source).
