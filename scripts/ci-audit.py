#!/usr/bin/env python3
"""ci-audit: CI-CORE contract conformance for estate workflow files.

The 2026-12-12 estate CI audit (345 repos, 1,437 first-party workflow
files) found the reusable kit workflows (rust-kit et al.) good where they
are used, but 44% non-adoption, 56% of files running with the default
write-all GITHUB_TOKEN, 775 files without `timeout-minutes`, and ~160
zero-cache cargo workflows (est. 800-1,200 paid minutes/day). CI-CORE.md
codifies the contract; this script is its machine check (C7).

Checks (per repo under the root, on `.github/workflows/*.y*ml`):

  C3 permissions     HIGH   a workflow file has no top-level `permissions:`
                            and at least one job without a job-level one
  C3 secrets inline  HIGH   `${{ secrets.* }}` interpolated inside a
                            `run:` block (leak surface; use `env:`)
  C2 kit pin         HIGH   a kit reusable workflow called `@main`/`@master`
                            (mutable supply chain; pin `kit-v1`+ tags)
  C4 timeout         MED    a job without `timeout-minutes` (360 min hang
                            default)
  C4 cache           MED    a workflow runs cargo with no rust-cache,
                            actions/cache, or sccache
  C1 consumption     MED    a Cargo repo with no kit reusable-workflow call
                            anywhere (pre-template inline drift)

Reported as summary stats, not findings: ubuntu-latest share,
`fetch-depth: 0` count. Deliberately out of scope, owned elsewhere:
cross-repo pin consistency (check-pin-consistency.py, Loop 26), zizmor
injection/pin scanning (STANDARDS-INDEX workflow-security row), Forgejo
mirrors (ADR-0023), repo settings (audit-repo-settings.py).

Advisory by default: the first run necessarily reports the estate as it
is, and a gate that red-lights every unrelated PR teaches people to
ignore it (LOOP.md graduation applies). `--strict` fails on any finding.

Files ending in `.disabled` are the canonical soft-off form and are
skipped. Requires PyYAML (present on GitHub runners and this fleet).

Usage:
  ci-audit.py [--root DIR] [--repo DIR] [--limit N] [--strict] [--json]
Exit: 0 clean or advisory drift, 1 any finding with --strict, 2 usage
error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ci-audit: PyYAML is required (pip install pyyaml / pacman -S python-yaml)", file=sys.stderr)
    sys.exit(2)

DEFAULT_ROOT = pathlib.Path.home() / "dev/src/github.com/WyattAu"
KIT_PATH = re.compile(r"engineering-standards/\.github/workflows/")
KIT_MUTABLE = re.compile(r"engineering-standards/\.github/workflows/[^@]+@(main|master)")
SECRET_IN_RUN = re.compile(r"\$\{\{\s*secrets\.")
USES_LINE = re.compile(r"^\s*-?\s*uses:\s*(\S+)")
CARGO_STEP = re.compile(r"\bcargo\s+(build|test|clippy|fmt|check|bench|doc)")
CACHE_HINT = re.compile(r"rust-cache|actions/cache|sccache")


def load_workflow(path: pathlib.Path):
    """Parse one workflow file; returns (doc, error)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        return yaml.safe_load(text), None
    except yaml.YAMLError as exc:
        return None, str(exc).splitlines()[0]


def step_is_cargo(step: dict) -> bool:
    run = step.get("run")
    if isinstance(run, str) and CARGO_STEP.search(run):
        return True
    if isinstance(run, list) and any(isinstance(l, str) and CARGO_STEP.search(l) for l in run):
        return True
    return False


def secrets_in_run(step: dict) -> bool:
    run = step.get("run")
    chunks = []
    if isinstance(run, str):
        chunks.append(run)
    elif isinstance(run, list):
        chunks.extend(l for l in run if isinstance(l, str))
    return any(SECRET_IN_RUN.search(c) for c in chunks)


def check_workflow(repo: str, path: pathlib.Path, doc) -> list[tuple[str, str, str]]:
    """Returns (severity, code, detail) findings for one workflow file."""
    rel = f"{repo}/{path.relative_to(path.parents[2])}" if repo == "-" else f"{repo}/{path.name}"
    findings: list[tuple[str, str, str]] = []

    if not isinstance(doc, dict):
        findings.append(("HIGH", "ci-unparseable", rel))
        return findings

    jobs = doc.get("jobs")
    jobs = jobs if isinstance(jobs, dict) else {}

    # C3 permissions: top-level block, else every job must carry its own.
    has_top = "permissions" in doc
    jobs_missing_perm = [name for name, job in jobs.items()
                         if isinstance(job, dict) and "permissions" not in job]
    if not has_top and jobs_missing_perm:
        findings.append(("HIGH", "ci-permissions", f"{rel}: jobs without permissions: {', '.join(jobs_missing_perm[:4])}"))

    cargo_somewhere = False
    cache_somewhere = bool(CACHE_HINT.search(path.read_text(encoding="utf-8", errors="replace")))

    for name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        # C4 timeout per job. A reusable-call job cannot carry one
        # (schema forbids it); the called workflow owns its timeouts.
        calls_reusable = isinstance(job.get("uses"), str) and ".github/workflows/" in job["uses"]
        if "timeout-minutes" not in job and not calls_reusable:
            findings.append(("MED", "ci-timeout", f"{rel}: job '{name}' has no timeout-minutes (360 min default)"))
        steps = job.get("steps")
        if not isinstance(steps, list):
            continue
        for step in steps:
            if not isinstance(step, dict):
                continue
            cargo_somewhere = cargo_somewhere or step_is_cargo(step)
            # C3 secrets never interpolated inside run:.
            if secrets_in_run(step):
                findings.append(("HIGH", "ci-secrets-inline", f"{rel}: job '{name}' interpolates ${{{{ secrets.* }}}} inside run:"))

    # C4 cache for cargo workflows; kit callers are exempt (rust-kit caches).
    uses_lines = [m.group(1) for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
                  if (m := USES_LINE.match(line))]
    is_kit_caller = any(KIT_PATH.search(u) for u in uses_lines)
    if cargo_somewhere and not cache_somewhere and not is_kit_caller:
        findings.append(("MED", "ci-cache", f"{rel}: runs cargo with no rust-cache/actions/cache/sccache"))
    # C2 kit callers must not track a mutable branch.
    for u in uses_lines:
        if KIT_MUTABLE.search(u):
            findings.append(("HIGH", "ci-kit-pin", f"{rel}: kit workflow called on mutable ref: {u}"))
    return findings


def scan_repo(repo_dir: pathlib.Path) -> dict:
    """Audit one repo; returns its result dict."""
    wf_dir = repo_dir / ".github" / "workflows"
    files = sorted(p for p in wf_dir.glob("*.y*ml") if not p.name.endswith(".disabled")) if wf_dir.is_dir() else []
    findings: list[tuple[str, str, str]] = []
    parse_errors = 0
    for path in files:
        doc, err = load_workflow(path)
        if err:
            parse_errors += 1
            findings.append(("HIGH", "ci-unparseable", f"{repo_dir.name}/{path.name}: {err}"))
            continue
        findings.extend(check_workflow(repo_dir.name, path, doc))

    is_cargo_repo = (repo_dir / "Cargo.toml").is_file()
    if is_cargo_repo and files:
        any_kit = any(KIT_PATH.search(p.read_text(encoding="utf-8", errors="replace")) for p in files)
        if not any_kit:
            findings.append(("MED", "ci-consumption", f"{repo_dir.name}: Cargo repo, no kit reusable-workflow call (C1 inline drift)"))

    n_high = sum(1 for s, _, _ in findings if s == "HIGH")
    n_med = sum(1 for s, _, _ in findings if s == "MED")
    return {
        "repo": repo_dir.name,
        "files": len(files),
        "parse_errors": parse_errors,
        "high": n_high,
        "med": n_med,
        "findings": [{"severity": s, "code": c, "detail": d} for s, c, d in findings],
    }


def load_exceptions(path: pathlib.Path) -> dict[str, set[str]]:
    """repo -> declared finding codes (CI-CORE SM rules: declared + dated)."""
    data = yaml.safe_load(path.read_text()) or {}
    out: dict[str, set[str]] = {}
    for entry in data.get("exceptions") or []:
        out.setdefault(entry["repo"], set()).update(entry.get("codes") or [])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="CI-CORE contract conformance audit")
    ap.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT, help="estate root containing repo dirs")
    ap.add_argument("--repo", type=pathlib.Path, help="audit a single repo dir (gate mode)")
    ap.add_argument("--limit", type=int, help="cap repos scanned")
    ap.add_argument("--strict", action="store_true", help="exit 1 on any finding")
    ap.add_argument("--fail-on", choices=["any", "high"], default=None,
                    help="exit 1 when findings at this severity exist (any = default strict behaviour)")
    ap.add_argument("--estate", type=pathlib.Path,
                    help="estate.yml registry (default: the one beside this script's repo)")
    ap.add_argument("--exclude-forks", action="store_true",
                    help="skip repos marked fork in estate.yml (ADR-0032)")
    ap.add_argument("--exceptions", type=pathlib.Path,
                    help="declared-exceptions YAML; declared findings are reported, not failed")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    targets: list[pathlib.Path]
    if args.repo:
        if not args.repo.is_dir():
            print(f"ci-audit: no such repo dir: {args.repo}", file=sys.stderr)
            return 2
        targets = [args.repo]
    else:
        if not args.root.is_dir():
            print(f"ci-audit: no such root: {args.root}", file=sys.stderr)
            return 2
        targets = sorted(d for d in args.root.iterdir() if d.is_dir() and (d / ".github" / "workflows").is_dir())
        if args.exclude_forks:
            estate = args.estate or pathlib.Path(__file__).resolve().parents[1] / "estate.yml"
            if estate.is_file():
                data = yaml.safe_load(estate.read_text()) or {}
                forks = {name for name, entry in (data.get("repos") or {}).items()
                         if isinstance(entry, dict) and (entry.get("_seen") or {}).get("fork")}
                targets = [d for d in targets if d.name not in forks]
            else:
                print(f"ci-audit: --exclude-forks but no estate.yml at {estate}", file=sys.stderr)
                return 2
        if args.limit:
            targets = targets[: args.limit]

    results = [scan_repo(t) for t in targets]
    declared = {"HIGH": 0, "MED": 0}
    exc = load_exceptions(args.exceptions) if args.exceptions and args.exceptions.is_file() else {}
    for r in results:
        for f in r["findings"]:
            if f["code"] in exc.get(r["repo"], set()):
                f["declared"] = True
                declared[f["severity"]] += 1
        r["high"] = sum(1 for f in r["findings"] if f["severity"] == "HIGH" and not f.get("declared"))
        r["med"] = sum(1 for f in r["findings"] if f["severity"] == "MED" and not f.get("declared"))
    total_high = sum(r["high"] for r in results)
    total_med = sum(r["med"] for r in results)
    dirty = sum(1 for r in results if r["high"] or r["med"])

    if args.json:
        print(json.dumps({"repos": len(results), "high": total_high, "med": total_med,
                          "declared_high": declared["HIGH"], "declared_med": declared["MED"],
                          "dirty_repos": dirty, "results": results}, indent=2))
    else:
        for r in results:
            if r["high"] or r["med"]:
                print(f"{r['repo']}: {r['high']} HIGH, {r['med']} MED ({r['files']} files)")
                for f in r["findings"]:
                    mark = " (declared)" if f.get("declared") else ""
                    print(f"  [{f['severity']}] {f['code']}: {f['detail']}{mark}")
        print(f"\n{len(results)} repos audited: {dirty} dirty, {total_high} HIGH, {total_med} MED"
              + (f" (+{declared['HIGH']} HIGH, {declared['MED']} MED declared exceptions)" if exc else ""))

    if args.fail_on == "high" and total_high:
        return 1
    if (args.strict or args.fail_on == "any") and (total_high or total_med):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
