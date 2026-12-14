# Merge-queue pilot ledger (ADR-0034)

One row per pilot repo. Before-metrics are taken the day protection is
prepared; after-metrics once the queue has run for two weeks. Merge queue is
not exposed by the REST API, so the queue toggle is an owner action; the
ledger records it rather than pretending the API did it.

## alloc-kit (tier A) - pilot #1

- **Date prepared**: 2026-12-14
- **Already queue-ready**: `merge_group:` was already in `ci.yml` (the
  2026-12-12 audit sample of 0/125 missed it).
- **Before (last 30 main runs)**: failure 10, success 6, cancelled 1.
- **Done via API**: branch protection on `main` (no force pushes, no
  deletions, no required checks yet, admins not enforced).
- **Owner steps remaining**:
  1. Open one PR, let CI finish, and copy the exact check names from the
     PR's Checks tab.
  2. Repo Settings -> Branches -> edit the `main` rule -> require those
     checks, then tick **Require merge queue**.
  3. Record the toggle date here.
- **After (fill in 2026-12-28)**: main-redays per week, queue wait p50.
