#!/usr/bin/env python3
"""Apply the estate's branch rulesets from versioned JSON.

rulesets/ is the policy of record (a JSON file per class), this script is the
enforcer: it derives each repo's class from estate.yml + the repo's kit
callers, fills measured values (required check names come from the repo's
latest workflow run, never guessed), and applies rulesets idempotently via
the GitHub API.

Classes:
  protect-main  every registered repo: no deletion, no force-push
  tier-a-main   repos whose kit caller declares `tier: a`: adds required
                status checks + merge queue (checks are the latest run's
                job names; merge queue is skipped until a run exists)

Usage:
  apply-rulesets.py [--root DIR] [--repo NAME] [--apply] [--json]
  dry-run by default; --apply performs PUT/POST.
Exit: 0 ok, 1 failures with --apply, 2 usage error.
"""
from __future__ import annotations
import argparse, json, pathlib, re, subprocess, sys

ES = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path.home() / "dev/src/github.com/WyattAu"
RULESETS = ES / "rulesets"
OWNER = "WyattAu"


def gh(*args: str) -> tuple[int, str]:
    p = subprocess.run(["gh", *args], capture_output=True, text=True)
    return p.returncode, (p.stdout or p.stderr).strip()


def registered_repos() -> list[str]:
    code, out = gh("api", f"/users/{OWNER}/repos?per_page=100", "--paginate",
                   "--jq", ".[].name")
    return sorted(set(out.split())) if code == 0 else []


def tier_a_repos() -> set[str]:
    found = set()
    for repo in ROOT.iterdir():
        wf = repo / ".github/workflows"
        if wf.is_dir() and any("tier: a" in f.read_text(errors="replace")
                              for f in wf.glob("*.y*ml")):
            found.add(repo.name)
    return found


def repo_meta(repo: str) -> dict:
    code, out = gh("api", f"/repos/{OWNER}/{repo}",
                   "--jq", "{private, archived, fork}")
    if code != 0:
        return {}
    try:
        return json.loads(out)
    except ValueError:
        return {}


def estate_forks() -> set[str]:
    import yaml
    data = yaml.safe_load((ES / "estate.yml").read_text()) or {}
    return {name for name, entry in (data.get("repos") or {}).items()
            if isinstance(entry, dict) and (entry.get("_seen") or {}).get("fork")}


def latest_check_names(repo: str) -> list[str]:
    # Required checks must come from a PULL_REQUEST run: a scheduled
    # workflow's check can never run on a PR and would block every merge
    # (measured on OmniRust-template, 2026-12-15: required "update").
    code, out = gh("api", f"/repos/{OWNER}/{repo}/actions/runs?event=pull_request&per_page=1",
                   "--jq", ".workflow_runs[0].id // empty")
    if code != 0 or not out:
        return []
    code, jobs = gh("api", f"/repos/{OWNER}/{repo}/actions/runs/{out}/jobs",
                    "--jq", "[.jobs[].name] | unique | .[]")
    if code != 0:
        return []
    return [j for j in jobs.splitlines() if j]


def owner_is_user() -> bool:
    """Merge queue is refused for user-owned repos (measured 2026-12-15:
    422 Invalid rule 'merge_queue'; available only to organizations)."""
    code, out = gh("api", f"/users/{OWNER}", "--jq", ".type")
    return code == 0 and out.strip() == "User"


def desired_rulesets(repo: str, tier_a: bool, private: bool = False,
                     merge_queue_possible: bool = True) -> list[dict]:
    out = [{"file": RULESETS / "protect-main.json",
            "payload": json.loads((RULESETS / "protect-main.json").read_text())}]
    if tier_a:
        payload = json.loads((RULESETS / "tier-a-main.json").read_text())
        # require only the CI-CORE gate check, not every check a PR emits
        checks = [c for c in latest_check_names(repo) if "ci-audit" in c]
        rules = []
        for rule in payload["rules"]:
            if rule["type"] == "required_status_checks":
                if not checks:
                    continue  # nothing measured: do not invent check names
                rule["parameters"]["required_status_checks"] = [
                    {"context": c} for c in checks]
            if rule["type"] == "merge_queue" and (not checks or private or not merge_queue_possible):
                continue  # needs checks; org-owned public repos only (measured)
            rules.append(rule)
        payload["rules"] = rules
        out.append({"file": RULESETS / "tier-a-main.json", "payload": payload})
    return out


def existing_rulesets(repo: str) -> dict[str, int]:
    code, out = gh("api", f"/repos/{OWNER}/{repo}/rulesets")
    if code != 0:
        return {}
    try:
        return {r["name"]: r["id"] for r in json.loads(out)}
    except (ValueError, TypeError):
        return {}


def apply_ruleset(repo: str, payload: dict, existing: dict[str, int], dry: bool) -> str:
    name = payload["name"]
    body = json.dumps(payload)
    if dry:
        return f"would {'update' if name in existing else 'create'} {name}"
    if name in existing:
        p = subprocess.run(["gh", "api", "-X", "PUT",
                            f"/repos/{OWNER}/{repo}/rulesets/{existing[name]}",
                            "--input", "-"], input=body, capture_output=True, text=True)
        return f"updated {name}" if p.returncode == 0 else f"PUT-FAIL {name}: {(p.stderr or '')[:80]}"
    p = subprocess.run(["gh", "api", "-X", "POST",
                        f"/repos/{OWNER}/{repo}/rulesets", "--input", "-"],
                       input=body, capture_output=True, text=True)
    return f"created {name}" if p.returncode == 0 else f"POST-FAIL {name}: {(p.stderr or '')[:80]}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=pathlib.Path, default=ROOT)
    ap.add_argument("--repo", help="single repo name")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    repos = registered_repos()
    if not repos:
        print("apply-rulesets: could not list repos", file=sys.stderr)
        return 2
    if args.repo:
        repos = [args.repo]
    ta = tier_a_repos()
    forks = estate_forks()
    report = []
    for repo in repos:
        if repo in forks:
            continue
        meta = repo_meta(repo)
        if meta.get("archived"):
            report.append({"repo": repo, "ruleset": "-", "result": "skipped archived"})
            continue
        existing = existing_rulesets(repo)
        for item in desired_rulesets(repo, repo in ta, private=bool(meta.get("private")),
                                     merge_queue_possible=not owner_is_user()):
            msg = apply_ruleset(repo, item["payload"], existing, dry=not args.apply)
            report.append({"repo": repo, "ruleset": item["payload"]["name"], "result": msg})
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        from collections import Counter
        for r in report:
            if "FAIL" in r["result"]:
                print(f"{r['repo']}: {r['result']}")
        print(Counter(r["result"].split()[0] + " " + r["ruleset"] for r in report).most_common())
    return 1 if any("FAIL" in r["result"] for r in report) else 0


if __name__ == "__main__":
    sys.exit(main())
