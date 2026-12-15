#!/usr/bin/env python3
"""Graph-vs-manifest reconcile (ADR-0042, INFO class).

estate.yml is the declaration of record; estate.meta.graph.json is
observation. This companion to estate-audit.py reports repos present in
one but not the other. Advisory only: exit 0 always; findings are INFO.

Usage:
    estate-graph-reconcile.py           # human-readable
    estate-graph-reconcile.py --json    # machine-readable
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GRAPH = pathlib.Path.home() / "dev/src/github.com/WyattAu/estate-registries/graph/estate.meta.graph.json"
GRAPH_MAX_AGE_DAYS = 8


def load_manifest_repos() -> dict[str, dict]:
    import yaml  # estate-audit.py dependency; same environment
    man = yaml.safe_load((ROOT / "estate.yml").read_text())
    return man.get("repos", {}) or {}


def load_graph() -> dict:
    raw = json.loads(GRAPH.read_text())
    if raw.get("fmt") != "estate.data" or raw.get("kind") != "estate.registries.meta-graph":
        raise SystemExit(f"graph envelope invalid: {GRAPH}")
    return raw["data"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    import datetime as dt
    age_days = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromtimestamp(
        GRAPH.stat().st_mtime, dt.timezone.utc)).total_seconds() / 86400
    stale = age_days > GRAPH_MAX_AGE_DAYS

    man_repos = load_manifest_repos()
    graph = load_graph()
    graph_repos = {k: v.get("kind", "unknown") for k, v in graph["repos"].items()}

    only_graph = sorted(set(graph_repos) - set(man_repos))
    only_manifest = sorted(set(man_repos) - set(graph_repos))

    DEV_ROOT = pathlib.Path.home() / "dev/src/github.com/WyattAu"

    def origin_of(name: str) -> str:
        r = subprocess.run(["git", "-C", str(DEV_ROOT / name),
                            "remote", "get-url", "origin"],
                           capture_output=True, text=True)
        return (r.stdout or "").strip() or "(no origin)"

    findings = {
        "graph_age_days": round(age_days, 1),
        "graph_stale": stale,
        "manifest_repos": len(man_repos),
        "graph_repos": len(graph_repos),
        "in_graph_not_manifest": {n: {"kind": graph_repos[n], "origin": origin_of(n)}
                                  for n in only_graph},
        "in_manifest_not_graph": sorted(only_manifest),
    }
    if args.json:
        print(json.dumps(findings, indent=1, sort_keys=True))
        return 0
    print(f"graph-vs-manifest reconcile: manifest={len(man_repos)} graph={len(graph_repos)} "
          f"age={findings['graph_age_days']}d" + (" STALE" if stale else ""))
    for name, info in findings["in_graph_not_manifest"].items():
        print(f"  INFO in-graph-not-manifest: {name} (kind={info['kind']}, origin={info['origin']})")
    for name in findings["in_manifest_not_graph"]:
        print(f"  INFO in-manifest-not-graph: {name}")
    if not only_graph and not only_manifest:
        print("  no divergence")
    return 0


if __name__ == "__main__":
    sys.exit(main())
