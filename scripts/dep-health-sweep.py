#!/usr/bin/env python3
"""Weekly dependency-health sweep over the kit repos (ROADMAP Part 8 O-2).

For each repo in the matrix: shallow-clone it, run `cargo audit` and
`cargo deny check advisories` against the committed lockfile (no build),
scan the advisory-ignore configs for `Expiry:` comments, and emit a
markdown job-summary table. Findings FAIL the run; the run never fixes
anything (docs/dependency-response.md is the response runbook).

Detection bound: 7 days, by construction of the weekly cron. This sweep
is detection and reporting only; every response is a human action taken
through the runbook's playbooks.

Expiry scanning is comment-grep by design and its blind spots are real:
an ignore entry with no `Expiry:` comment is invisible to this scanner,
and one shared comment block attributing a single date to several
advisories cannot be split apart. The durable record for any ignore is
its reachability doc; this scan is the tripwire, not the ledger.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta

DEFAULT_REPOS = [
    "algo-kit", "ds-kit", "type-kit", "alloc-kit", "enc-kit",
    "math-kit", "pipe-kit", "hash-kit", "num-kit", "test-kit",
    "bench-kit",
]

# Comment-grep contract (documented brittleness): the estate writes
# `Owner:` and `Expiry: YYYY-MM-DD` into the comment block above an
# ignore entry, per docs/dependency-response.md. String-form entries in
# `.cargo/audit.toml` cannot carry metadata fields, so comments are the
# only carrier there; cargo-vet exemptions carry no metadata at all, so
# vet entries opt into this sweep only when a comment is added.
EXPIRY_RE = re.compile(r"Expiry:\s*(\d{4}-\d{2}-\d{2})")
OWNER_RE = re.compile(r"Owner:\s*\S")
EXPIRY_FILES = [
    "deny.toml",
    ".cargo/audit.toml",
    "supply-chain/config.toml",
    "supply-chain/audits.toml",
]

WARN_DAYS = 30
CMD_TIMEOUT = 900


@dataclass
class ExpiryEntry:
    file: str
    line: int
    expiry: str
    cls: str  # "expired" | "expiring" | "ok"


@dataclass
class RepoResult:
    repo: str
    audit: str = "skip: no lockfile"
    deny: str = "skip: no deny.toml"
    detail: str = ""
    expiries: list[ExpiryEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    failed: bool = False


def classify_expiry(expiry: date, today: date) -> str:
    if expiry < today:
        return "expired"
    if expiry <= today + timedelta(days=WARN_DAYS):
        return "expiring"
    return "ok"


def scan_expiry_comments(repo_dir: pathlib.Path, today: date) -> tuple[list[ExpiryEntry], list[str]]:
    """Collect Expiry: comments from the known ignore configs.

    Blind spots (by design, documented in the module docstring): entries
    without an Expiry comment are invisible; a shared block attributing
    one date to several advisories is reported once, unattributed.
    """
    entries: list[ExpiryEntry] = []
    owner_warnings: list[str] = []
    for rel in EXPIRY_FILES:
        path = repo_dir / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        file_entries: list[ExpiryEntry] = []
        for lineno, line in enumerate(text.splitlines(), start=1):
            match = EXPIRY_RE.search(line)
            if not match:
                continue
            try:
                parsed = date.fromisoformat(match.group(1))
            except ValueError:
                file_entries.append(ExpiryEntry(rel, lineno, match.group(1), "unparseable"))
                continue
            file_entries.append(ExpiryEntry(rel, lineno, match.group(1), classify_expiry(parsed, today)))
        if file_entries and not OWNER_RE.search(text):
            owner_warnings.append(f"{rel}: Expiry entries present but no Owner: comment")
        entries.extend(file_entries)
    return entries, owner_warnings


def run_tool(cmd: list[str], cwd: pathlib.Path) -> bool:
    """Stream tool output into the job log; return pass/fail by exit code."""
    try:
        proc = subprocess.run(cmd, cwd=cwd, timeout=CMD_TIMEOUT)
    except subprocess.TimeoutExpired:
        print(f"::error::{' '.join(cmd)} timed out after {CMD_TIMEOUT}s in {cwd.name}")
        return False
    return proc.returncode == 0


def sweep_repo(repo: str, workdir: pathlib.Path, today: date) -> RepoResult:
    dest = workdir / repo
    result = RepoResult(repo=repo)
    clone = subprocess.run(
        ["git", "clone", "--quiet", "--depth", "1",
         f"https://github.com/WyattAu/{repo}.git", str(dest)],
        capture_output=True, text=True, timeout=CMD_TIMEOUT,
    )
    if clone.returncode != 0:
        # Fail loud, not blind: the clone is unauthenticated, so a
        # private or missing repo surfaces here instead of passing
        # silently (the gate-must-not-lie rule).
        result.failed = True
        result.detail = "clone failed (absent or private; sweep clones unauthenticated)"
        return result

    if (dest / "Cargo.lock").is_file():
        result.audit = "pass" if run_tool(["cargo", "audit"], dest) else "fail"
    if (dest / "deny.toml").is_file():
        # `advisories` also enforces the template's `yanked = "deny"`
        # setting, so this one check carries yank detection on the
        # lockfile for every repo that adopted templates/deny.toml.
        result.deny = "pass" if run_tool(["cargo", "deny", "check", "advisories"], dest) else "fail"

    if result.audit == "fail" or result.deny == "fail":
        result.failed = True
        result.detail = "audit/deny reported findings - docs/dependency-response.md"
    if result.audit.startswith("skip") and result.deny.startswith("skip"):
        result.warnings.append("no Cargo.lock audit surface (no lockfile, no deny.toml)")

    result.expiries, owner_warnings = scan_expiry_comments(dest, today)
    result.warnings.extend(owner_warnings)
    if any(e.cls == "expired" for e in result.expiries):
        # An expired ignore is a stale verdict: the 90-day clock bought a
        # re-check and nobody took it. The advisory is still suppressed
        # for the tools (they do not read comments), so without this the
        # gate stays green forever.
        result.failed = True
    return result


def render_summary(results: list[RepoResult], today: date) -> str:
    lines = [
        f"## Dependency health sweep ({today.isoformat()})",
        "",
        "Detection only. Response playbooks: docs/dependency-response.md.",
        "",
        "| repo | cargo audit | cargo deny advisories | expired | expiring (<=30d) | verdict |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        expired = sum(1 for e in r.expiries if e.cls == "expired")
        expiring = sum(1 for e in r.expiries if e.cls == "expiring")
        verdict = "FAIL" if r.failed else ("warn" if r.warnings or expiring else "pass")
        lines.append(
            f"| {r.repo} | {r.audit} | {r.deny} | {expired} | {expiring} | {verdict} |"
        )
    details: list[str] = []
    for r in results:
        if r.detail:
            details.append(f"- **{r.repo}**: {r.detail}")
        for e in r.expiries:
            if e.cls in ("expired", "expiring", "unparseable"):
                details.append(f"- **{r.repo}** {e.cls}: `{e.file}:{e.line}` expiry {e.expiry}")
        for w in r.warnings:
            details.append(f"- **{r.repo}** warning: {w}")
    if details:
        lines.extend(["", "### Findings and warnings", ""])
        lines.extend(details)
    lines.extend([
        "",
        "Playbooks: yank -> `cargo update -p <crate> --precise <last non-yanked>`;"
        " CVE fixed -> targeted `--precise`;"
        " CVE unfixed -> reachability doc + dated ignores;"
        " first-party -> vet resync in the same commit.",
    ])
    return "\n".join(lines) + "\n"


def annotate(results: list[RepoResult]) -> None:
    for r in results:
        if r.failed:
            print(f"::error title=deps-health::{r.repo}::{r.detail or 'sweep failed'}")
        for e in r.expiries:
            if e.cls in ("expired", "unparseable"):
                print(f"::error title=deps-health::{r.repo}::{e.cls} ignore expiry {e.expiry} at {e.file}:{e.line}")
            elif e.cls == "expiring":
                print(f"::warning title=deps-health::{r.repo}::ignore expiry {e.expiry} within {WARN_DAYS}d at {e.file}:{e.line}")
        for w in r.warnings:
            print(f"::warning title=deps-health::{r.repo}::{w}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repos", nargs="*", default=None,
                        help="repo matrix override (default: the 11 kit repos)")
    parser.add_argument("--summary", default=None,
                        help="markdown summary path (default: $GITHUB_STEP_SUMMARY or stdout)")
    parser.add_argument("--workdir", default=None,
                        help="clone root (default: a private temp dir)")
    args = parser.parse_args(argv)

    repos = args.repos if args.repos else DEFAULT_REPOS
    today = date.today()
    cleanup = args.workdir is None
    workdir = pathlib.Path(args.workdir) if args.workdir else pathlib.Path(tempfile.mkdtemp(prefix="deps-health-"))
    try:
        results = [sweep_repo(repo, workdir, today) for repo in repos]
    finally:
        if cleanup:
            subprocess.run(["rm", "-rf", str(workdir)], check=False)

    summary = render_summary(results, today)
    target = args.summary or os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        pathlib.Path(target).open("a", encoding="utf-8").write(summary)
    print(summary)

    annotate(results)
    return 1 if any(r.failed for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
