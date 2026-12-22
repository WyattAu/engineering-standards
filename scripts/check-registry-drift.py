#!/usr/bin/env python3
"""check-registry-drift: estate.yml vs the live GitHub repo list.

Registry entries are the input of every generator (kit callers, AGENTS.md,
Pages audit), so a wrong entry poisons downstream tools silently. This
reports entries whose repo no longer exists (ghosts), entries whose name
moved (rename or transfer, detected by the API redirect), and repos on
GitHub that the registry never mentions.

Needs an authenticated `gh` (network). Not part of `make survey` for that
reason; run it after renames or on a schedule.

Usage: check-registry-drift.py [--owner NAME] [--json]
Exit: 0 no drift, 1 drift found, 2 input error.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]


def gh(*args: str) -> str:
    proc = subprocess.run(["gh", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "gh failed")
    return proc.stdout


def resolve(name: str, owner: str) -> str | None:
    """Current full name via the API redirect, or None when the repo is gone."""
    try:
        return gh("api", f"repos/{owner}/{name}", "--jq", ".full_name").strip()
    except RuntimeError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--owner", default=None, help="defaults to estate.yml owner")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        reg = yaml.safe_load((ROOT / "estate.yml").read_text())
        owner = args.owner or reg.get("owner") or "WyattAu"
        live = {r["name"] for r in json.loads(gh(
            "repo", "list", owner, "--limit", "1000",
            "--json", "name,isArchived", ))} 
    except (OSError, RuntimeError, yaml.YAMLError, json.JSONDecodeError) as exc:
        print(f"check-registry-drift: {exc}", file=sys.stderr)
        return 2
    names = set((reg.get("repos") or {}).keys())
    ghosts, moved = [], []
    for n in sorted(names - live):
        full = resolve(n, owner)
        if full is None:
            ghosts.append(n)
        elif full != f"{owner}/{n}":
            moved.append((n, full))
    unregistered = sorted(live - names)
    if args.json:
        print(json.dumps({"ghosts": ghosts, "moved": moved,
                          "unregistered": unregistered}, indent=1))
    else:
        for n in ghosts:
            print(f"GHOST        {n}: in the registry, gone from GitHub")
        for old, new in moved:
            print(f"MOVED        {old} -> {new}")
        for n in unregistered:
            print(f"UNREGISTERED {n}: on GitHub, not in the registry")
        print(f"\n{len(ghosts)} ghost(s), {len(moved)} moved, {len(unregistered)} unregistered")
    return 1 if (ghosts or moved or unregistered) else 0


if __name__ == "__main__":
    sys.exit(main())
