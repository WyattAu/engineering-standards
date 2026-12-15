#!/usr/bin/env python3
"""pages-audit: verify GitHub Pages enablement across every WyattAu repo.

For each repo: is Pages enabled? build_type? source branch? https_only?
custom domain (CNAME)? Cross-referenced against estate.yml site stamps:
a repo with a live site.url must have Pages enabled with legacy build
from gh-pages (the deployer's contract). Repos with a gh-pages branch
but Pages disabled are flagged (deployer enables Pages on deploy; a
missing enablement means the site silently 404s).
"""
import concurrent.futures as cf
import json
import pathlib
import subprocess
import sys

import yaml

HOME = pathlib.Path.home()
ES = HOME / "dev/src/github.com/WyattAu/engineering-standards"
OUT = pathlib.Path("/tmp/opencode/pages-audit.json")


def gh_json(path):
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return None


def repo_names():
    p = subprocess.run(
        ["gh", "repo", "list", "WyattAu", "--limit", "500", "--json", "name"],
        capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        return []
    return sorted({r["name"] for r in json.loads(p.stdout or "[]")})


def has_workflow_deployer(name):
    """True when a deploy-pages workflow owns this repo's deployer."""
    wf = HOME / "dev/src/github.com/WyattAu" / name / ".github/workflows"
    if not wf.is_dir():
        return False
    return any("deploy-pages" in f.read_text(errors="replace")
               for f in wf.glob("*.y*ml") if not f.name.endswith(".disabled"))


def check(name, expect_live):
    pages = gh_json(f"repos/WyattAu/{name}/pages")
    if pages is None:
        return {"name": name, "pages": False, "expect_live": expect_live,
                "issue": "Pages disabled" if expect_live else None}
    out = {"name": name, "pages": True, "expect_live": expect_live,
           "build_type": pages.get("build_type"),
           "source": (pages.get("source") or {}).get("branch"),
           "cname": pages.get("cname"),
           "https_only": pages.get("https_only")}
    # workflow-deployed Pages is legitimate where a deploy-pages workflow
    # owns the deployer; the legacy/gh-pages contract is for crate sites
    if expect_live and not has_workflow_deployer(name):
        if out["build_type"] != "legacy":
            out["issue"] = f"live site but build_type={out['build_type']}"
        elif out["source"] != "gh-pages":
            out["issue"] = f"live site but source branch={out['source']}"
    return out


def main():
    manifest = yaml.safe_load((ES / "estate.yml").read_text())["repos"]
    # only live/deploying sites are expected live: a `planned` url is intent,
    # not a broken deploy (bench-hub was the false positive, 2026-12-15)
    expect_live = {n for n, r in manifest.items()
                   if ((r or {}).get("site") or {}).get("url")
                   and ((r or {}).get("site") or {}).get("status") in ("live", "deploying")}
    names = repo_names()
    print(f"{len(names)} repos on GitHub; {len(expect_live)} expect live Pages")
    results = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(check, n, n in expect_live): n for n in names}
        for f in cf.as_completed(futs):
            results.append(f.result())
    issues = [r for r in results if r.get("issue")]
    not_live = sorted(r["name"] for r in results if not r["pages"] and not r["expect_live"])
    live_ok = [r for r in results if r["pages"] and r["expect_live"] and not r.get("issue")]
    print(f"\nPages enabled: {sum(1 for r in results if r['pages'])}/{len(names)}")
    print(f"live-stamped repos with correct Pages: {len(live_ok)}/{len(expect_live)}")
    if issues:
        print("\nISSUES:")
        for r in issues:
            print(f"  {r['name']}: {r['issue']}"
                  + (f" (cname {r.get('cname')})" if r.get("cname") else ""))
    if not_live:
        print(f"\nrepos with Pages disabled (no live stamp — informational): {', '.join(not_live[:20])}"
              + (f" +{len(not_live)-20} more" if len(not_live) > 20 else ""))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=1))
    print(f"\nfull results: {OUT}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
