# Dependency response: the runbook (Part 8 O-2)

Status: ADOPTED (2026-12-04). Owner: WyattAu estate ops.
Companion: `dependency-major-bump-playbook.md` for estate-initiated
major migrations (the inverse of this runbook: we move the fleet,
upstream doesn't move us).
Scope: every estate Rust repo. Detection: the weekly deps-health sweep
(`.github/workflows/deps-health.yml`) plus the per-PR audit/deny/vet gates.
This document encodes the responses that were previously improvised under
time pressure, so a firing gate maps to a playbook instead of a scramble.

| Situation | Playbook | Worked example |
|---|---|---|
| Dependency yanked upstream | 1 | aileron-maint `39a8455` (pin-project-lite) |
| CVE/RUSTSEC with an available fix | 2 | `a9020b0` (cookie, url) |
| CVE/RUSTSEC with no fix | 3 | `docs/dalek-0620-reachability.md` (RUSTSEC-2026-0620) |
| Lockfile change touches first-party crates | 4 | accessctl `8bd2d8d` |

Detection bound is 7 days by construction of the weekly cron; a finding may
sit up to one sweep before it is seen. That is the budget the playbooks are
written against. Nothing in this runbook is auto-applied to a repository:
the opt-in fix job prepares a verified working tree, and a human reviews and
lands it.

## Playbook 1: yanked dependency

Verdict first: a yank is not a vulnerability; it is a broken build waiting
for the next fresh resolution. Respond fast, move nothing else.

1. **Look the version up on the crates.io API before touching the
   lockfile.** The "latest" may itself be the yanked version (in the
   pin-project-lite incident, 0.2.12 through 0.2.18 were ALL yanked and
   0.2.19 was the first good one; blindly pinning "latest" would have
   pinned the yank):

   ```sh
   curl -fsSL https://crates.io/api/v1/crates/<crate>/versions \
     | python3 -c 'import json,sys; [print(v["num"], "YANKED" if v["yanked"] else "ok") for v in json.load(sys.stdin)["versions"]]'
   ```

2. Pin the last non-yanked version, targeted:

   ```sh
   cargo update -p <crate> --precise <last non-yanked>
   ```

3. **Bump the vet exemption in the SAME commit** if the pinned version
   differs from the exempted one (playbook 4). A lockfile change without
   its vet resync is the estate's most frequent CI red.

4. Push. Commit message names the yank and the resolved version.

Worked example: aileron-maint `39a8455`, pin-project-lite `--precise 0.2.19`
(0.2.12 to 0.2.18 all yanked), exemption bumped in the same commit.

Yank detection rides on the weekly sweep: repos that adopted
`templates/deny.toml` carry `yanked = "deny"` under `[advisories]`, so
`cargo deny check advisories` fails the sweep on any yanked pin in the
committed lockfile.

## Playbook 2: CVE with an available fix

Verdict first: a fix exists, so the response is a version move and nothing
else. No reachability analysis is required before the bump.

1. Update targeted, never broad:

   ```sh
   cargo update -p <crate> --precise <first fixed version>
   ```

2. **Never run a full `cargo update` as part of an incident response.**
   This is the imap-chain rule: full re-resolution rewrites the entire
   lockfile graph, so unrelated majors and minors enter the same commit as
   the security fix, the review surface explodes, and the fix can no longer
   be bisected or reverted independently. A broad update is scheduled work
   through the dependency cooldown policy (ADR-0020), never an incident
   action.

3. Bump the vet exemption in the SAME commit (playbook 4), then push.

Worked example: `a9020b0`, targeted `--precise` updates for the cookie and
url CVEs, one advisory per lockfile line moved.

## Playbook 3: CVE with no fix (the reachability path)

Verdict first: with no patched release there is nothing to bump to, so the
response is a documented decision, not a version move. The template is
`docs/dalek-0620-reachability.md` (RUSTSEC-2026-0620, curve25519-dalek);
follow its five sections in order:

1. **Advisory surface**: what exactly is vulnerable, under which versions
   and which preconditions. Record the impact direction and who is
   unaffected, verbatim from the advisory.
2. **Estate usage map**: every repo pulling the crate, the full dependency
   chain to it, and whether any estate code uses the crate's API directly
   (from lockfiles; one table row per repo).
3. **API trace**: grep for direct use, then trace each consumer's calls
   down to the vulnerable surface. Include the decisive checks: toolchain
   pins, feature/cfg selection, and the CPUs of every host that compiles
   or runs the code.
4. **Verdict**: NOT-REACHABLE, REACHABLE, or UNKNOWN with the residue
   stated explicitly. Every UNKNOWN names the fact that would resolve it.
5. **Consequence plan**, branching on the verdict:

   - **NOT-REACHABLE**: add dated ignore entries to the repo's audit
     config (`deny.toml` ignore list, `.cargo/audit.toml` ignore list,
     or a comment-tagged exemption in the cargo-vet store). Every entry
     carries owner + expiry (see "Expiry discipline" below) and cites the
     reachability doc by path.
   - **REACHABLE**: the bump program lands ALONE. Its own commit (or PR),
     containing only the version moves that close the exposure, nothing
     else in it. Sequencing directive, not style: a reachable
     vulnerability fix must be independently revertable and its review
     must see only the fix. If the fix requires a major bump, that major
     lands in the same alone-commit, and consumers follow in separate
     reviewed commits after it.
   - **UNKNOWN**: treat as REACHABLE until the residue resolves. Do not
     write ignore entries against an UNKNOWN verdict.

The dalek worked example: verdict NOT-REACHABLE (nightly-gated backend,
no IFMA-capable host, keys not attacker-chosen), consequence plan path (b):
dated ignores in accessctl `deny.toml` and aileron-maint `.cargo/audit.toml`,
both expiring 2027-03-04 with re-check triggers listed in the doc.

## Playbook 4: first-party crates and the vet resync

Verdict first: any lockfile change in a repo that gates on `cargo vet`
must leave the vet store consistent IN THE SAME COMMIT. A lockfile commit
without its resync is a guaranteed second red run.

```sh
cargo generate-lockfile            # or the targeted update from playbook 1/2
python3 scripts/resync-vet-exemptions.py --write
cargo vet --locked                 # the gate, before pushing
```

The order is load-bearing and `--write` handles it (it runs `cargo vet fmt`
itself; see docs/cargo-vet.md for why unformatted stores refuse to report
coverage). Worked example: accessctl `8bd2d8d`, resync + exemption bump in
the same commit as the lockfile change.

## Expiry discipline

Every ignore entry written by playbook 3 has an owner and an expiry.
Defaults: owner is WyattAu estate ops; expiry is 90 days out. Formats per
tool, from the dalek template:

- `deny.toml`: comment block above the ignore string, carrying the
  rationale, the reachability doc path, `Owner:` and `Expiry: YYYY-MM-DD`.
- `.cargo/audit.toml`: string-form entries reject map-form metadata, so
  date/owner/expiry go in the comment block above the entry.
- cargo-vet (`supply-chain/config.toml`): exemptions carry no metadata
  fields; the reachability doc is the durable record. An `Expiry:` comment
  above the exemption additionally opts the entry into the weekly sweep.

The weekly sweep reports every `Expiry:` date within 30 days as a warning
and fails the run on any date already in the past (an expired ignore is a
stale verdict: the tools still honor the suppression, so without this the
gate would stay green forever). Re-check triggers, not just the clock,
close an entry: the dalek doc names four (upstream fix landing, build
config changes, new host silicon, dependency chain changes).

Known brittleness, by design: the sweep's expiry scan is a comment grep.
An entry with no `Expiry:` comment is invisible to it, and one shared
comment block cannot be split across several advisories. The runbook and
the reachability docs are the ledger; the grep is the tripwire.

## The weekly sweep

`.github/workflows/deps-health.yml`: cron Tue 07:00 UTC (distinct from
estate-audit Mon 06:00 and security Fri 08:00), over the kit repos
(algo-kit, ds-kit, type-kit, alloc-kit, enc-kit, math-kit, pipe-kit,
hash-kit, num-kit, test-kit, bench-kit). Per repo, no build: `cargo audit`
and `cargo deny check advisories` (which also enforces the template's
`yanked = "deny"`), plus the expiry scan described above. Canonical logic
in `scripts/dep-health-sweep.py`, self-tested by
`scripts/test-dep-health-sweep.py`. Output is a job-summary table and
inline annotations. The scheduled run never fixes, never opens issues,
never pushes: detection is automated, response is this runbook.

## Scripted response (opt-in, O-8)

`workflow_dispatch` with `fix=true` adds a second job that runs
`scripts/dep-health-fix.py` (self-test: `scripts/test-dep-health-fix.py`).
For each kit repo it applies the playbooks above to a clone:

1. Findings come from `cargo deny --format json check advisories` (repos
   with `deny.toml`) or `cargo audit --json` (repos without), so IDs,
   crates, and fix availability are read from the tool, not guessed.
2. Fixable findings get one targeted
   `cargo update -p <crate>@<current> --precise <version>`, where the
   version is the latest non-yanked release at or above the advisory floor
   that the graph accepts (`--dry-run` is the compatibility oracle). A full
   `cargo update` is never run.
3. No-fix findings get a documented ignore in `deny.toml` (or
   `.cargo/audit.toml`) with the advisory title as reason,
   `Owner: WyattAu estate ops`, and an expiry 90 days out, in the fleet
   block style. An advisory already ignored is left alone.
4. The vet store is resynced (`cargo vet fmt`, then the resync script or a
   direct exemption bump) and gated with `cargo vet --locked`.
5. The tree is verified: advisory gate clean and `cargo check --workspace`
   green. The script exits nonzero on any residual finding or failed check.

The default mode is `--dry-run` (plan only, `Cargo.lock` restored). With
`--write` the working tree is kept for review and its diff is uploaded as
an artifact. The script never commits and never pushes.
