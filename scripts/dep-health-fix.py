#!/usr/bin/env python3
"""Scripted advisory-response sweep over the kit repos (ROADMAP Part 8 O-8).

The weekly deps-health sweep detects; this script responds. For each repo
in the matrix it runs the repo's advisory gate, classifies every finding
as fixable or no-fix, and applies the docs/dependency-response.md
playbooks:

- fixable (yanked pin, or advisory with a patched release): one targeted
  `cargo update -p <crate>@<current> --precise <version>` per crate,
  where the version is the latest non-yanked release at or above the
  advisory's fixed floor that the current graph accepts. A full
  `cargo update` is never run (the imap-chain rule).
- no-fix (unmaintained, unsound, notice, no patched release): a
  documented ignore in deny.toml (or .cargo/audit.toml) carrying the
  reason, `Owner: WyattAu estate ops` and an expiry 90 days out,
  matching the fleet block style (type-kit is the reference).
- vet: `cargo vet fmt`, then the resync script (or a direct exemption
  bump) and `cargo vet --locked` as the gate, in the same working tree
  as the lockfile change.

Modes:
  --dry-run (default)  plan only: report the fix/ignore plan per repo. The
                       plan is computed on the disposable clone and
                       Cargo.lock is restored afterwards, byte for byte.
  --write              edit the cloned working tree, then verify it.

The script NEVER commits or pushes: its job ends at a verified working
tree (advisory gate clean, cargo vet --locked passes, cargo check
--workspace green) for a human or agent to review. In --write mode the
workdir is kept and its path printed.

Exit status: 0 when nothing is left to do or everything verified; 1 when
any finding remains (dry-run with findings, or a residual after --write),
a fix cannot be resolved, or verification fails.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass, field
from datetime import date, timedelta

DEFAULT_REPOS = [
    "algo-kit", "ds-kit", "type-kit", "alloc-kit", "enc-kit",
    "math-kit", "pipe-kit", "hash-kit", "num-kit", "test-kit",
    "bench-kit",
]

OWNER = "WyattAu estate ops"
IGNORE_TTL_DAYS = 90
CMD_TIMEOUT = 1800
CRATES_IO = "https://crates.io/api/v1/crates/{crate}/versions"
USER_AGENT = "dep-health-fix (github.com/WyattAu/engineering-standards)"

VERSION_RE = re.compile(r"\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.-]+)?")


@dataclass
class Finding:
    code: str  # vulnerability|unmaintained|unsound|notice|yanked|...
    advisory_id: str  # empty for yanked (no advisory record)
    crate: str
    version: str
    title: str
    fix_floor: str | None  # None means no patched release is known


@dataclass
class RepoOutcome:
    repo: str
    tool: str = "none"
    path: str = ""
    fixes: list[tuple[str, str, str]] = field(default_factory=list)
    ignores: list[tuple[str, str]] = field(default_factory=list)  # id, expiry
    residuals: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    failed: bool = False


def version_key(version: str) -> tuple:
    """Order semver-ish strings numerically; a release sorts after its prereleases."""
    core, _, pre = version.partition("-")
    nums: list[int] = []
    for part in core.split("."):
        try:
            nums.append(int(part))
        except ValueError:
            nums.append(0)
    return (tuple(nums), 0 if pre else 1, pre)


def solution_floor(notes: list[str]) -> str | None:
    """Extract the fixed floor from a cargo-deny `Solution:` note."""
    for note in notes:
        if not note.startswith("Solution:"):
            continue
        if "No safe upgrade" in note:
            return None
        match = re.search(r">=\s*(" + VERSION_RE.pattern + ")", note)
        return match.group(1) if match else None
    return None


def _krate(graphs: list) -> tuple[str, str]:
    for graph in graphs or []:
        krate = graph.get("Krate") or {}
        if krate.get("name"):
            return krate["name"], krate.get("version", "")
    return "", ""


def parse_deny_json(text: str) -> list[Finding]:
    """Parse `cargo deny --format json` NDJSON diagnostics into findings.

    Two shapes exist: advisory diagnostics carry `fields.advisory` plus
    top-level `code`/`graphs`/`notes`; the yanked diagnostic carries
    everything under `fields` and has no advisory record.
    """
    findings: list[Finding] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") != "diagnostic":
            continue
        fields = obj.get("fields") or {}
        advisory = fields.get("advisory")
        if advisory:
            crate, version = _krate(obj.get("graphs") or [])
            findings.append(
                Finding(
                    code=obj.get("code") or "advisory",
                    advisory_id=advisory.get("id") or "",
                    crate=advisory.get("package") or crate,
                    version=version,
                    title=advisory.get("title") or obj.get("message") or "",
                    fix_floor=solution_floor(obj.get("notes") or []),
                )
            )
        elif fields.get("code") == "yanked":
            crate, version = _krate(fields.get("graphs") or [])
            if crate:
                findings.append(
                    Finding(
                        code="yanked",
                        advisory_id="",
                        crate=crate,
                        version=version,
                        title=fields.get("message") or "yanked crate",
                        # A yank has no advisory floor: any non-yanked
                        # release strictly above the current pin is a fix.
                        fix_floor=version,
                    )
                )
    return dedupe(findings)


def parse_audit_json(text: str) -> list[Finding]:
    """Parse `cargo audit --json` vulnerabilities plus informational warnings."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    findings: list[Finding] = []

    def advisory_floor(versions: dict | None) -> str | None:
        for patched in (versions or {}).get("patched") or []:
            match = re.search(r">=\s*(" + VERSION_RE.pattern + ")", patched)
            if match:
                return match.group(1)
        return None

    for entry in (data.get("vulnerabilities") or {}).get("list") or []:
        advisory = entry.get("advisory") or {}
        package = entry.get("package") or {}
        findings.append(
            Finding(
                code="vulnerability",
                advisory_id=advisory.get("id") or "",
                crate=advisory.get("package") or package.get("name") or "",
                version=package.get("version") or "",
                title=advisory.get("title") or "",
                fix_floor=advisory_floor(entry.get("versions")),
            )
        )
    for kind, entries in (data.get("warnings") or {}).items():
        for entry in entries or []:
            advisory = entry.get("advisory") or {}
            package = entry.get("package") or {}
            crate = advisory.get("package") or package.get("name") or ""
            version = package.get("version") or ""
            if kind == "yanked":
                findings.append(Finding(kind, "", crate, version, "yanked crate", version))
            else:
                findings.append(
                    Finding(
                        code=kind,
                        advisory_id=advisory.get("id") or "",
                        crate=crate,
                        version=version,
                        title=advisory.get("title") or kind,
                        fix_floor=advisory_floor(entry.get("versions")),
                    )
                )
    return dedupe(findings)


def dedupe(findings: list[Finding]) -> list[Finding]:
    seen: set[tuple] = set()
    unique: list[Finding] = []
    for finding in findings:
        key = (finding.code, finding.advisory_id, finding.crate, finding.version)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return unique


def run(cmd: list[str], cwd: pathlib.Path, timeout: int = CMD_TIMEOUT,
        env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True,
        timeout=timeout, env=env,
    )


def collect_findings(repo_dir: pathlib.Path) -> tuple[list[Finding], str, list[str]]:
    """Run the repo's advisory gate and return findings, tool name, notes."""
    if (repo_dir / "deny.toml").is_file():
        proc = run(["cargo", "deny", "--format", "json", "check", "advisories"], repo_dir)
        return parse_deny_json(proc.stdout + proc.stderr), "cargo deny", []
    if (repo_dir / "Cargo.lock").is_file():
        proc = run(["cargo", "audit", "--json"], repo_dir)
        return parse_audit_json(proc.stdout), "cargo audit", []
    return [], "none", ["no Cargo.lock: nothing to sweep"]


def fetch_crate_versions(crate: str, timeout: int = 30) -> list[dict] | None:
    request = urllib.request.Request(
        CRATES_IO.format(crate=crate), headers={"User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response).get("versions", [])
    except Exception:
        return None


def candidate_versions(versions: list[dict], floor: str, current: str,
                       limit: int = 8) -> list[str]:
    """Non-yanked, non-prerelease releases at or above the floor, newest first."""
    candidates = []
    for entry in versions:
        num = entry.get("num") or ""
        if entry.get("yanked") or "-" in num or num == current:
            continue
        if version_key(num) < version_key(floor):
            continue
        candidates.append(num)
    candidates.sort(key=version_key, reverse=True)
    return candidates[:limit]


def resolve_precise(repo_dir: pathlib.Path, crate: str, current: str,
                    floor: str, versions: list[dict]) -> str | None:
    """Highest non-yanked fixed release the current dependency graph accepts.

    `cargo update --dry-run --precise` is the compatibility oracle: the
    highest release that satisfies every version requirement in the graph
    wins, and a rejected candidate (major incompatible with a consumer)
    falls through to the next one without touching the lockfile.
    """
    for candidate in candidate_versions(versions, floor, current):
        proc = run(
            ["cargo", "update", "-p", f"{crate}@{current}",
             "--precise", candidate, "--dry-run"],
            repo_dir,
        )
        if proc.returncode == 0:
            return candidate
    return None


def plan_fixes(findings: list[Finding]) -> dict[tuple[str, str], str]:
    """Group fixable findings by crate pin, keeping the highest floor."""
    plan: dict[tuple[str, str], str] = {}
    for finding in findings:
        if finding.fix_floor is None or not finding.crate:
            continue
        key = (finding.crate, finding.version)
        floor = plan.get(key)
        if floor is None or version_key(finding.fix_floor) > version_key(floor):
            plan[key] = finding.fix_floor
    return plan


def pin_in_lockfile(repo_dir: pathlib.Path, crate: str, version: str) -> bool:
    lockfile = repo_dir / "Cargo.lock"
    if not lockfile.is_file():
        return False
    text = lockfile.read_text(encoding="utf-8", errors="replace")
    return re.search(
        rf'^name = "{re.escape(crate)}"\nversion = "{re.escape(version)}"',
        text, re.MULTILINE) is not None


def existing_ignore(text: str, advisory_id: str) -> bool:
    return re.search(r'["\']' + re.escape(advisory_id) + r'["\']', text) is not None


def ignore_block(advisory_id: str, title: str, expiry: str) -> str:
    reason = " ".join(title.split())
    if len(reason) > 120:
        reason = reason[:117] + "..."
    return "\n".join([
        f"  # {advisory_id}: {reason}",
        f"  # Owner: {OWNER}. Expiry: {expiry}.",
        f'  "{advisory_id}",',
    ]) + "\n"


def insert_ignore(text: str, section: str, block: str) -> str | None:
    """Append an entry to the `ignore` array of a TOML section, or None."""
    lines = text.splitlines(keepends=True)
    start = None
    for index, line in enumerate(lines):
        if re.match(rf"^\s*\[{re.escape(section)}\]\s*(#.*)?$", line):
            start = index
            break
    if start is None:
        return None
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if re.match(r"^\s*\[", lines[index]):
            end = index
            break
    section_text = "".join(lines[start:end])
    match = re.search(r"^(\s*ignore\s*=\s*\[)(.*?)^(\s*\])", section_text,
                      re.MULTILINE | re.DOTALL)
    if match:
        insertion = match.start(3)
        updated = section_text[:insertion] + block + section_text[insertion:]
    else:
        match = re.search(r"^(\s*ignore\s*=\s*\[)(.*?)(\])", section_text,
                          re.MULTILINE | re.DOTALL)
        if match:
            insertion = match.start(3)
            updated = section_text[:insertion] + block + section_text[insertion:]
        else:
            header_end = section_text.find("\n") + 1
            updated = (section_text[:header_end] + "ignore = [\n" + block + "]\n"
                       + section_text[header_end:])
    return "".join(lines[:start]) + updated + "".join(lines[end:])


def ignore_target(repo_dir: pathlib.Path) -> pathlib.Path:
    deny = repo_dir / "deny.toml"
    if deny.is_file():
        return deny
    return repo_dir / ".cargo" / "audit.toml"


def write_ignore(repo_dir: pathlib.Path, advisory_id: str, title: str,
                 expiry: str) -> str:
    path = ignore_target(repo_dir)
    text = path.read_text(encoding="utf-8") if path.is_file() else "[advisories]\n"
    if existing_ignore(text, advisory_id):
        return "already ignored"
    updated = insert_ignore(text, "advisories", ignore_block(advisory_id, title, expiry))
    if updated is None:
        return "no [advisories] section to extend"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(updated, encoding="utf-8")
    return "ignored"


def bump_exemption(repo_dir: pathlib.Path, crate: str, old_version: str,
                   new_version: str) -> bool:
    config = repo_dir / "supply-chain" / "config.toml"
    if not config.is_file():
        return False
    text = config.read_text(encoding="utf-8")
    pattern = re.compile(
        rf'(\[\[exemptions\.{re.escape(crate)}\]\]\nversion = )"{re.escape(old_version)}"'
    )
    updated, count = pattern.subn(rf'\1"{new_version}"', text)
    if count:
        config.write_text(updated, encoding="utf-8")
    return bool(count)


def resync_vet(repo_dir: pathlib.Path,
               fixes: list[tuple[str, str, str]]) -> tuple[list[str], bool]:
    """Format the vet store, resync exemptions, then gate on cargo vet --locked."""
    notes: list[str] = []
    if not (repo_dir / "supply-chain").is_dir() or not fixes:
        return notes, True
    run(["cargo", "vet", "fmt"], repo_dir)
    script = repo_dir / ".standards" / "scripts" / "resync-vet-exemptions.py"
    if not script.is_file():
        script = pathlib.Path(__file__).resolve().parent / "resync-vet-exemptions.py"
    if script.is_file():
        proc = run([sys.executable, str(script), "--write"], repo_dir)
        if proc.returncode != 0:
            notes.append("resync-vet-exemptions --write failed")
    else:
        for crate, old, new in fixes:
            if not bump_exemption(repo_dir, crate, old, new):
                notes.append(f"no vet exemption to bump for {crate} {old}")
    proc = run(["cargo", "vet", "--locked"], repo_dir)
    if proc.returncode != 0:
        notes.append("cargo vet --locked failed")
        return notes, False
    return notes, True


def verify(repo_dir: pathlib.Path) -> tuple[bool, list[str]]:
    findings, tool, _ = collect_findings(repo_dir)
    if findings:
        summary = ", ".join(sorted({f.advisory_id or f"{f.crate}@{f.version}" for f in findings}))
        return False, [f"{tool}: residual findings: {summary}"]
    env = dict(os.environ)
    env.setdefault("CARGO_TARGET_DIR", str(pathlib.Path.home() / ".cache" / "cargo-target"))
    proc = run(["cargo", "check", "--workspace"], repo_dir, env=env)
    if proc.returncode != 0:
        return False, ["cargo check --workspace failed"]
    return True, []


def process_repo(repo: str, workdir: pathlib.Path, today: date,
                 write: bool) -> RepoOutcome:
    outcome = RepoOutcome(repo=repo)
    dest = workdir / repo
    outcome.path = str(dest)
    # An existing checkout under the workdir is reused as-is: --workdir may
    # point at a scratch tree (validation) or at clones kept from a prior run.
    if not (dest / ".git").is_dir():
        clone = run(
            ["git", "clone", "--quiet", "--depth", "1",
             f"https://github.com/WyattAu/{repo}.git", str(dest)],
            workdir,
        )
        if clone.returncode != 0:
            outcome.failed = True
            outcome.notes.append("clone failed (absent or private; sweep clones unauthenticated)")
            return outcome

    findings, outcome.tool, notes = collect_findings(dest)
    outcome.notes.extend(notes)
    if not findings:
        return outcome

    lockfile = dest / "Cargo.lock"
    original_lock = lockfile.read_bytes() if lockfile.is_file() else None
    try:
        # Fixes are applied sequentially in both modes. Dry-run gets an exact
        # plan (a fix can resolve companion pins, e.g. serde pulls serde_core
        # and serde_derive at the same version) and restores Cargo.lock in the
        # finally block below, so the clone is byte-identical afterwards.
        for (crate, current), floor in sorted(plan_fixes(findings).items()):
            if not pin_in_lockfile(dest, crate, current):
                outcome.notes.append(
                    f"{crate}@{current}: already resolved by an earlier update")
                continue
            versions = fetch_crate_versions(crate)
            if versions is None:
                outcome.notes.append(f"{crate}@{current}: crates.io lookup failed")
                continue
            precise = resolve_precise(dest, crate, current, floor, versions)
            if precise is None:
                outcome.notes.append(
                    f"{crate}@{current}: no compatible non-yanked release >= {floor}")
                continue
            proc = run(
                ["cargo", "update", "-p", f"{crate}@{current}", "--precise", precise],
                dest)
            if proc.returncode != 0:
                outcome.notes.append(
                    f"{crate}@{current}: targeted update to {precise} failed")
                continue
            outcome.fixes.append((crate, current, precise))

        expiry = (today + timedelta(days=IGNORE_TTL_DAYS)).isoformat()
        remaining, _, notes = collect_findings(dest)
        outcome.notes.extend(notes)
        for finding in remaining:
            if finding.fix_floor is not None:
                outcome.residuals.append(
                    f"{finding.advisory_id or finding.crate}@{finding.version} still fixable")
                continue
            if not finding.advisory_id:
                outcome.residuals.append(f"{finding.crate}@{finding.version} (yanked)")
                continue
            if not write:
                target = ignore_target(dest)
                text = target.read_text(encoding="utf-8") if target.is_file() else ""
                if existing_ignore(text, finding.advisory_id):
                    outcome.ignores.append((finding.advisory_id, "existing"))
                else:
                    outcome.ignores.append((finding.advisory_id, expiry))
                continue
            status = write_ignore(dest, finding.advisory_id, finding.title, expiry)
            if status == "ignored":
                outcome.ignores.append((finding.advisory_id, expiry))
            elif status == "already ignored":
                outcome.ignores.append((finding.advisory_id, "existing"))
            else:
                outcome.residuals.append(f"{finding.advisory_id} ({status})")

        if write:
            vet_notes, vet_ok = resync_vet(dest, outcome.fixes)
            outcome.notes.extend(vet_notes)
            ok, verify_notes = verify(dest)
            outcome.notes.extend(verify_notes)
            outcome.failed = bool(outcome.residuals) or not ok or not vet_ok
        else:
            # Dry-run fails when there was work to do, like the detection sweep.
            outcome.failed = bool(findings)
    finally:
        if not write and original_lock is not None:
            lockfile.write_bytes(original_lock)
    return outcome


def render_summary(outcomes: list[RepoOutcome], today: date, write: bool) -> str:
    mode = "write (working tree only, never committed)" if write else "dry-run"
    lines = [
        f"## Dependency response sweep ({today.isoformat()}, {mode})",
        "",
        "Playbooks: docs/dependency-response.md. Targeted updates only; no full cargo update.",
        "",
        "| repo | tool | fixed | ignored | residual | verdict |",
        "|---|---|---|---|---|---|",
    ]
    for o in outcomes:
        verdict = "FAIL" if o.failed else "pass"
        lines.append(
            f"| {o.repo} | {o.tool} | {len(o.fixes)} | {len(o.ignores)} |"
            f" {len(o.residuals)} | {verdict} |"
        )
    details: list[str] = []
    for o in outcomes:
        for crate, old, new in o.fixes:
            verb = "fixed" if write else "would fix"
            details.append(f"- **{o.repo}** {verb}: `{crate}` {old} -> {new}")
        for advisory_id, expiry in o.ignores:
            verb = "ignored" if write else "would ignore"
            state = "already ignored" if expiry == "existing" else f"expires {expiry}"
            details.append(f"- **{o.repo}** {verb}: `{advisory_id}` ({state})")
        for residual in o.residuals:
            details.append(f"- **{o.repo}** residual: {residual}")
        for note in o.notes:
            details.append(f"- **{o.repo}** note: {note}")
    if details:
        lines.extend(["", "### Actions", ""])
        lines.extend(details)
    if write:
        lines.extend(["", "Working trees (kept for review):"])
        lines.extend(f"- `{o.path}`" for o in outcomes)
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repos", nargs="*", default=None,
                        help="repo matrix override (default: the 11 kit repos)")
    parser.add_argument("--write", action="store_true",
                        help="edit the cloned working trees (default: dry-run plan only)")
    parser.add_argument("--summary", default=None,
                        help="markdown summary path (default: $GITHUB_STEP_SUMMARY or stdout)")
    parser.add_argument("--workdir", default=None,
                        help="clone root (default: a private temp dir; kept on --write;"
                             " existing checkouts are reused)")
    args = parser.parse_args(argv)

    repos = args.repos if args.repos else DEFAULT_REPOS
    today = date.today()
    cleanup = args.workdir is None and not args.write
    workdir = pathlib.Path(args.workdir) if args.workdir else pathlib.Path(
        tempfile.mkdtemp(prefix="deps-health-fix-"))
    workdir.mkdir(parents=True, exist_ok=True)
    try:
        outcomes = [process_repo(repo, workdir, today, args.write) for repo in repos]
    finally:
        if cleanup:
            subprocess.run(["rm", "-rf", str(workdir)], check=False)

    summary = render_summary(outcomes, today, args.write)
    target = args.summary or os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        pathlib.Path(target).open("a", encoding="utf-8").write(summary)
    print(summary)
    return 1 if any(o.failed for o in outcomes) else 0


if __name__ == "__main__":
    sys.exit(main())
