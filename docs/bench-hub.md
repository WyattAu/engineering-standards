# bench-hub in rust-kit

`bench-ingest` (default `false`) turns the existing `bench` job's output into
bench-hub records and compares the current commit against its parent with
explicit noise floors. It is the CI half of roadmap M-12 (bench-hub adoption,
audit 2026-12-09 wave 2).

## Input contract

```yaml
quality:
  uses: WyattAu/engineering-standards/.github/workflows/rust-kit.yml@<pin>
  with:
    bench-ingest: true
    # at least one measurement source must also be on:
    bench-regression: true   # criterion wall-clock output
    iai: true                # iai-callgrind counter output
```

`bench-ingest` without `bench-regression` or `iai` skips the job (nothing to
ingest). The job reuses `bench-runner`, so wall-clock comparisons stay on the
pinned-core runner ADR-0022 requires.

## Flow

1. `bench` runs as before and, when `bench-ingest` is on, uploads
   `bench-criterion` (the criterion tree) and `bench-iai` (the iai text
   output) as run artifacts.
2. `bench-ingest` downloads them and writes the head record:
   `bench-hub ingest --repo <owner/name> --commit <sha> ...`.
3. It checks out `HEAD^` (fetch-depth 2), re-runs the same bench commands,
   and writes the base record for the parent commit.
4. `bench-hub compare --base <parent> --head <sha>` prints the PASS/REGRESS
   table (criterion floor 2%, iai floor 0.5%), appends it to the step
   summary, and uploads the records as `bench-hub-results`.

## iai summary

`bench-hub iai-summary <file>...` reads raw iai-callgrind output and emits
`bench metric value` lines, the grammar `ingest --iai` consumes. Both the
head and the parent measurement are converted with it, so the summary
grammar lives in bench-hub instead of an inline awk transform in the
workflow.

## How the binary is obtained

bench-hub is not published; the job builds it from source at a pinned rev:

```bash
cargo install --locked --git https://github.com/WyattAu/bench-hub \
  --rev 0fd095186158a16aea208e4766cba8fed4883d0c bench-hub
```

An unpinned install would silently change behaviour with bench-hub HEAD. Bump
the rev deliberately, together with the input contract, and record the reason
in the commit.

## Storage (interim)

The results directory is just a path. Today the envelope files
(`<results-dir>/<owner__name>/<commit>.json`) are uploaded as GitHub Actions
artifacts (30 days); bench output artifacts live 7 days. A hosted results
store (and the Grafana feed) is a later step: until it exists, artifacts are
the only cross-run store, which is also why the base record is measured in
the same run rather than fetched.

## Advisory first loop

The job is `continue-on-error: true` for its first loop (AGENTS.md rule 3,
advisory-one-loop doctrine). A regression prints a warning and the table,
never a red gate. It graduates once the floors are measured on the estate
runners with real data.

Known limits of the first loop:

- Criterion compares two separate runner allocations; the 2% floor absorbs
  ordinary noise but not a different CPU model.
- The parent commit must still compile with the current toolchain. When it
  does not, the job warns and stops (advisory).
- iai's vertical summary is not bench-hub's record grammar; the job now
  converts it with `bench-hub iai-summary` (the inline awk transform is
  gone).

## extra-apt

`extra-apt` (string, default `""`) appends caller-declared apt packages to the
Linux build-header provisioning in every rust-kit job:

```yaml
with:
  extra-apt: "webkit2gtk-4.1-dev libgtk-3-dev libsqlite3-dev libdbus-1-dev"
```

The packages are installed even when the common headers (ALSA, fontconfig)
already exist. The value is passed through `env`, never interpolated into
`run:` text.
