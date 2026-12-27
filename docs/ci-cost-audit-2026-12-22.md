# CI cost audit (2026-12-22)

> Informative MEASURE report, not a standard. Sample: 10 active repos, runs
> created since 2026-11-22, latest 100 runs per repo. Recorded because
> STANDARDS-INDEX has no row for runner cost, and a permanent red gate is a
> gate nobody reads.

## Verdict

Sampled runner time is 428 minutes (7.1 hours) over 30 days across 10 repos.
Three findings dominate: `security` in engineering-standards is red 31 of 31
runs; the `CI` workflow is red 168 of 174 runs (trade-tester 98/100, skygauge
50/50, fetch-kit 20/24); and fetch-kit's CI alone is 142 minutes, a third of
the sample.

## Method

One API call per repo, aggregated with awk:

```sh
gh api "repos/WyattAu/<repo>/actions/runs?per_page=100&created=%3E%3D2026-11-22" \
  --jq '.workflow_runs[] | [.name, .conclusion, ((.updated_at|fromdate) - (.run_started_at|fromdate))] | @tsv'
```

Duration is `updated_at - run_started_at`: execution time, excluding queue
wait. Minutes are sums of seconds. Caveats: the 100-run cap truncates busy
repos (skygauge, trade-tester, engineering-standards), so their totals are
lower bounds; the sample is 10 active repos, not the estate; `CI` and `ci`
are different workflow names in different repos.

## Per repo (30 days)

| Repo | Runs | Minutes |
|---|---|---|
| fetch-kit | 63 | 182 |
| skygauge | 100 | 75 |
| trade-tester | 100 | 52 |
| engineering-standards | 100 | 44 |
| pattern-standards | 6 | 35 |
| spec-standards | 10 | 12 |
| context-standards | 4 | 10 |
| estate-registries | 45 | 9 |
| seo-standards | 2 | 5 |
| standards | 5 | 4 |

## Per workflow (top 10 by minutes)

| Workflow | Runs | Minutes | Failures |
|---|---|---|---|
| CI | 174 | 216 | 168 |
| pages build and deployment | 60 | 60 | 0 |
| ci | 19 | 39 | 9 |
| docs | 55 | 36 | 29 |
| deploy-docs | 3 | 26 | 0 |
| security | 31 | 16 | 31 |
| scorecard | 29 | 14 | 0 |
| validate | 44 | 9 | 13 |
| vet-reconcile | 4 | 8 | 0 |
| doc-style | 7 | 2 | 0 |

## Findings

1. **A gate red 100 percent of the time is not a gate.** engineering-standards
   `security` failed 31 of 31 runs; `docs` failed 29 of 31. Either the job is
   broken or its result is ignored. Both are defects.
2. **The `CI` workflow is red almost always** in trade-tester (98/100),
   skygauge's CI (50/50), and fetch-kit (20/24). A branch whose CI cannot go
   green trains every session to bypass it.
3. **Cost concentrates**: fetch-kit CI averages 5.9 min per run; pattern-standards
   `deploy-docs` averages 8.7 min per run; skygauge's pages deployment is 54
   minutes for 50 one-minute runs.
4. **Cheap gates are not the problem**: scorecard (29 runs, 14 min, 0 failures)
   and estate-registries validation (45 runs, 9 min) are healthy.

## Resolution (2026-12-27, ADR-0051)

The operator declines GitHub billing. Per ADR-0051: Forgejo is the CI
authority (self-hosted runners); GitHub Actions runs the public mirror
only, and mirror jobs that cannot start for billing reasons are declared
capacity exceptions (SM-6), not estate failures. The "always-red" findings
above resolve as capacity exhaustion (trade-tester, skygauge) and one real
defect fixed since (fetch-kit's `cargo vet` coverage passes as of
2026-12-27; engineering-standards `security`'s 4 HIGH template-injection
findings fixed in `2a63c2d`). Canonical gates move to Forgejo workflows.

## Recommended actions

- Triage the always-red workflows first (one loop each): a red gate is either
  fixed or retired with a recorded reason, never left as wallpaper.
- Classify fetch-kit CI by blast radius, then time-slice per ADR-0036 (fast lane
  on PR, deep sweep on schedule) instead of paying 6 minutes per run.
- Re-measure quarterly with the command above; these numbers move.
