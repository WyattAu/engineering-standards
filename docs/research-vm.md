# The research VM split

Status: implemented by `scripts/research-submit.sh` (roadmap Q9-1).

The workshop runs on two machines: interactive work on the workstation, batch
research on hosting01 (the R730, 32 threads, 39G RAM, `/var/tmp` scratch).
The split exists so a grid search, a Monte Carlo sweep, or a training run
never competes with the editor for cores or memory, and so a laptop-class
failure never kills a multi-hour batch.

## The split rule

| Workload | Where | Why |
|---|---|---|
| Under ~2 minutes, single core | local | the ssh round trip costs more than the run |
| 2 to 5 minutes | local unless it already fans out across cores | judgement call, prefer local for a tight feedback loop |
| Over ~5 minutes | remote | never block the interactive machine on a batch |
| Multi-core, memory-heavy, or long (grids, Monte Carlo, training) | remote | hosting01 has 32 threads and scratch on `/var/tmp` |

Rule of thumb: if you would alt-tab away while it runs, submit it.

## Transport

Two paths, chosen by `--sync auto` (the default):

- **git**: when the directory is a clean git repo with an `origin` remote,
  the submit pushes the current commit and hosting01 checks it out under
  `/root/src/<repo>`. This is the AGENTS.md compute-offloading rule: the
  remote tree is exactly one commit, nothing drifts.
- **rsync**: for dirty working trees, non-repos, and data. Extra inputs
  travel through `--data PATH` into `<job>/data/` on the remote.

A dirty tree falls back to rsync automatically because a git push would
silently drop the uncommitted edits.

## Commands

```bash
# submit a batch command (it runs with cwd at the synced tree,
# RESEARCH_OUT points at the job's output directory)
scripts/research-submit.sh submit --name grid-run --data ./prices.parquet -- \
  'cargo run --release -p backtest -- --grid configs/grid.toml > "$RESEARCH_OUT/result.txt"'

# the whole queue, with remote state (queued/running/done/failed)
scripts/research-submit.sh status
scripts/research-submit.sh status --porcelain   # tab-separated for scripts

# pull a finished job's log, exit code, and output/ back locally
scripts/research-submit.sh fetch grid-run

# drop finished jobs (queue and results) older than 14 days
scripts/research-submit.sh clean --days 14 --dry-run
scripts/research-submit.sh clean --days 14 --remote   # also the remote dirs

# offline state-parsing test (fixtures, no ssh)
scripts/research-submit.sh self-test
```

## Layout

```
~/.local/share/research/queue/<job>/      local record: cmd, run.sh, created,
                                         origin (repo+commit+branch), host,
                                         sync mode, pid
~/.local/share/research/results/<job>/    fetched: log, exit_code, output/, fetched_at
hosting01:/var/tmp/research/<job>/        remote workdir: cmd, run.sh, pid, log,
                                         exit_code, output/, src/ or data/
```

State is derived, never stored: an exit marker means done (exit 0) or failed
(nonzero), a live pid means running, a log without a marker means the process
died unrecorded (failed), and an empty directory means queued. The probe that
implements this is the same code the self-test exercises against fixtures.

## hosting01

- `ssh -i ~/.config/opencode/keys/hosting01-deploy-ed25519 root@192.168.0.120`
- 32 threads, 39G RAM, scratch under `/var/tmp/research`.
- When the host is unreachable, `status` reports `unknown` per job instead of
  hanging, and `fetch` refuses anything that is not finished.
- Long jobs survive the ssh session: the runner is launched with
  `setsid nohup`, so closing the terminal does not kill the batch.

## Testing without the host

`scripts/research-submit.sh self-test` exercises the state probe against
fixtures (done, failed, lost, queued, running) with no ssh at all.
`--host local` runs the entire lifecycle (submit, status, fetch, clean) on
the local machine through the same code paths, for when hosting01 is down.
