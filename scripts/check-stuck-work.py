#!/usr/bin/env python3
"""check-stuck-work: repos carrying uncommitted changes older than N days.

Stuck work is invisible backlog: a session stopped mid-task and left changes
that block every automation touching the repo (rebase, hooks, pushes). This
reports them with the age of the oldest dirty file.

Usage: check-stuck-work.py [--root DIR] [--days N] [--json]
Exit: 0 none stuck, 1 stuck repos found, 2 usage error.
"""
from __future__ import annotations
import argparse, json, pathlib, subprocess, time


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=pathlib.Path,
                    default=pathlib.Path.home() / "dev/src/github.com/WyattAu")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    cutoff = time.time() - args.days * 86400
    stuck = []
    for repo in sorted(args.root.iterdir()):
        if not (repo / ".git").is_dir():
            continue
        p = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"],
                           capture_output=True, text=True)
        if p.returncode != 0 or not p.stdout.strip():
            continue
        oldest = None
        for line in p.stdout.splitlines():
            path = repo / line[3:].strip().split(" -> ")[-1].strip('"')
            try:
                mtime = path.stat().st_mtime
            except OSError:
                continue
            oldest = mtime if oldest is None else min(oldest, mtime)
        if oldest is not None and oldest < cutoff:
            age = int((time.time() - oldest) / 86400)
            stuck.append({"repo": repo.name, "age_days": age,
                          "files": len(p.stdout.splitlines())})
    stuck.sort(key=lambda s: -s["age_days"])
    if args.json:
        print(json.dumps(stuck, indent=1))
    else:
        for s in stuck:
            print(f"{s['age_days']:4d}d  {s['repo']}  ({s['files']} file(s))")
        print(f"\n{len(stuck)} repos with changes older than {args.days} days")
    return 1 if stuck else 0


if __name__ == "__main__":
    raise SystemExit(main())
