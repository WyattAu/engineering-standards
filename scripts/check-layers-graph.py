#!/usr/bin/env python3
"""check-layers-graph: L0 substrate never depends on L1 kits.

Reads two sources of truth and cross-checks them:
  - scripts/estate-tiers.json   crate/repo -> L0|L1|L2|L3
  - the estate meta-graph       repo -> estate_deps (repo-level edges)

Rule (the layer law, enforced at the repo-level approximation): a repo
classified L0 must not carry an estate dependency on a repo classified
L1. Substrate never imports kits; the dependency direction is the
architecture. Only edges where BOTH endpoints are tiered are checked;
untiered repos are a coverage gap, not a violation (reported as INFO).

Usage:
  python3 scripts/check-layers-graph.py           # check, exit 1 on violation
  python3 scripts/check-layers-graph.py --json    # report as JSON
Graph path: the estate-registries canon checkout (ADR-0042 consumer).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TIERS = HERE / "estate-tiers.json"
GRAPH = pathlib.Path.home() / "dev/src/github.com/WyattAu/estate-registries/graph/estate.meta.graph.json"


def load_envelope(path: pathlib.Path) -> dict:
    data = json.loads(path.read_text())
    if data.get("fmt") != "estate.data":
        raise SystemExit(f"{path}: not an estate.data envelope")
    if int(data.get("ver", 0)) < 1:
        raise SystemExit(f"{path}: envelope ver < 1")
    return data["data"]


def check(repos: dict, tiers: dict) -> tuple[list[dict], list[str]]:
    violations: list[dict] = []
    untiered: list[str] = []
    for repo, node in sorted(repos.items()):
        if repo not in tiers:
            untiered.append(repo)
            continue
        if tiers[repo] != "L0":
            continue
        for dep in node.get("estate_deps", []):
            dep_tier = tiers.get(dep)
            if dep_tier == "L1":
                violations.append({
                    "repo": repo,
                    "dep": dep,
                    "rule": "L0 must not depend on L1 (substrate never imports kits)",
                })
    return violations, untiered


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--graph", default=str(GRAPH))
    args = ap.parse_args()

    tiers_doc = json.loads(TIERS.read_text())
    tiers = {k: v for k, v in tiers_doc.items() if k != "_comment" and not k.startswith("_")}
    tiers.pop("tiers", None)
    repos = load_envelope(pathlib.Path(args.graph)).get("repos", {})

    violations, untiered = check(repos, tiers)
    report = {
        "repos_checked": len(repos),
        "l0_repos": sum(1 for r in repos if tiers.get(r) == "L0"),
        "violations": violations,
        "untiered_repos": len(untiered),
    }
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print(f"layers: {report['repos_checked']} repos, "
              f"{report['l0_repos']} L0, {len(violations)} violations, "
              f"{report['untiered_repos']} untiered (coverage gap, not violation)")
        for v in violations:
            print(f"  VIOLATION: L0 {v['repo']} -> L1 {v['dep']}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
