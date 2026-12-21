#!/usr/bin/env python3
"""check-cron-collisions: flag schedule entries that pile onto one minute.

Many repos at the same cron minute means a runner burst at that instant
(the 06:00 double-scan class). Default threshold: 5 repos on one schedule.

Usage: check-cron-collisions.py [--root DIR] [--threshold N]
Exit: 0 under threshold, 1 collisions, 2 usage error.
"""
from __future__ import annotations
import argparse, pathlib
from collections import defaultdict


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=pathlib.Path,
                    default=pathlib.Path.home() / "dev/src/github.com/WyattAu")
    ap.add_argument("--threshold", type=int, default=5)
    args = ap.parse_args()
    slots: dict[str, list[str]] = defaultdict(list)
    for repo in sorted(args.root.iterdir()):
        wf = repo / ".github/workflows"
        if not wf.is_dir():
            continue
        for f in wf.glob("*.y*ml"):
            if f.name.endswith(".disabled"):
                continue
            for line in f.read_text(errors="replace").splitlines():
                s = line.strip()
                if s.startswith("- cron:") or s.startswith("cron:"):
                    expr = s.split(":", 1)[1].strip()
                    expr = expr.split(" #")[0].split('" #')[0].strip().strip("\"'")
                    slots[expr].append(repo.name)
    hits = {k: v for k, v in slots.items() if len(v) >= args.threshold}
    for expr, repos in sorted(hits.items(), key=lambda kv: -len(kv[1])):
        print(f"{len(repos):3d} repos at '{expr}': {' '.join(sorted(repos)[:8])}")
    print(f"\n{len(slots)} distinct schedules, {len(hits)} at or above {args.threshold} repos")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
