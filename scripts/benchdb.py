#!/usr/bin/env python3
"""The benchmark database: every official label parsed into one store.

Reads the PR's comments over the GitHub API (gh), extracts each
"Official benchmark" report (the score, the commit, the box, the seed,
the ramp table, the hold table), and writes the estate.data-enveloped
JSON. The history is then queryable:

  benchdb.py --repo owner/name --pr 14 --out benchmarks.json
  benchdb.py --show benchmarks.json        # the score history, one line per label
  benchdb.py --step benchmarks.json 10000  # every label's 10k rows (the ramp + the hold)

The point: the scoreboard is a time series, not a comment scrollback;
the per-step rows are what an attribution actually needs.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

SCORE = re.compile(r"## Official benchmark: \*\*([\d,]+) players\*\*")
META = re.compile(r"Commit `([0-9a-f]+)` · server AWS `([^`]+)`, load generator `([^`]+)` · HOTSPOT_SEED `(\d+)`")
ROW = re.compile(r"^\| ([\d,]+) \| ([a-z_]+|\*\*pass\*\*) \| ([\d,]+) ms \| ([\d,]+) ms \| ([\d.]+%) \| (.*) \|$")


def parse_reports(bodies):
    """The PR comments -> the label reports, oldest first."""
    reports = []
    for body, created in bodies:
        m = SCORE.search(body)
        if not m:
            continue
        score = int(m.group(1).replace(",", ""))
        mm = META.search(body)
        rep = {
            "score": score,
            "posted_at": created,
            "commit": mm.group(1) if mm else "",
            "server": mm.group(2) if mm else "",
            "generator": mm.group(3) if mm else "",
            "seed": int(mm.group(4)) if mm else 0,
            "ramp": [],
            "holds": [],
        }
        # the tables: the ramp rows and the hold rows, tagged by the section
        section = ""
        for line in body.splitlines():
            if line.startswith("**Ramp**"):
                section = "ramp"
            elif line.startswith("**5-minute holds**"):
                section = "holds"
            r = ROW.match(line)
            if r and section:
                rep[section].append({
                    "players": int(r.group(1).replace(",", "")),
                    "verdict": r.group(2).strip("*"),
                    "tick_p95_ms": int(r.group(3).replace(",", "")),
                    "tick_p99_ms": int(r.group(4).replace(",", "")),
                    "visibility": float(r.group(5).rstrip("%")),
                    "why": r.group(6).strip(),
                })
        reports.append(rep)
    reports.sort(key=lambda r: r["posted_at"])
    return reports


def envelope(kind, data):
    return {
        "fmt": "estate.data",
        "ver": 1,
        "kind": kind,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data": data,
    }


def fetch(repo, pr):
    out = subprocess.run(
        ["gh", "pr", "view", str(pr), "--repo", repo, "--json", "comments",
         "--jq", r'.comments[] | "\(.createdAt)\u0001\(.body)\u0001\u0002"'],
        capture_output=True, text=True, check=True).stdout
    bodies = []
    for chunk in out.split("\u0002"):
        chunk = chunk.strip("\n")
        if not chunk:
            continue
        created, _, body = chunk.partition("\u0001")
        bodies.append((body, created))
    return bodies


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo")
    ap.add_argument("--pr", type=int)
    ap.add_argument("--out", default="benchmarks.json")
    ap.add_argument("--show")
    ap.add_argument("--step", nargs=2, metavar=("FILE", "PLAYERS"))
    args = ap.parse_args()

    if args.repo and args.pr:
        reports = parse_reports(fetch(args.repo, args.pr))
        env = envelope("arjaythedev.benchmarks", {"labels": reports})
        tmp = args.out + ".tmp"
        with open(tmp, "w") as f:
            json.dump(env, f, indent=1, sort_keys=True)
        import os
        os.replace(tmp, args.out)
        print(f"{len(reports)} labels -> {args.out}: " + ", ".join(str(r["score"]) for r in reports))
        return 0

    if args.show:
        data = json.load(open(args.show))["data"]
        for r in data["labels"]:
            best_hold = max((h["players"] for h in r["holds"] if h["verdict"] == "pass"), default=0)
            print(f"{r['posted_at'][:16]}  score {r['score']:>6}  hold-best {best_hold:>6}  commit {r['commit'][:7]}  seed {r['seed']}")
        return 0

    if args.step:
        path, players = args.step
        data = json.load(open(path))["data"]
        for r in data["labels"]:
            ramp = [x for x in r["ramp"] if x["players"] == int(players)]
            hold = [x for x in r["holds"] if x["players"] == int(players)]
            for x in ramp:
                print(f"{r['posted_at'][:16]} ramp {players}: {x['verdict']} p95 {x['tick_p95_ms']}ms p99 {x['tick_p99_ms']}ms vis {x['visibility']}% {x['why']}")
            for x in hold:
                print(f"{r['posted_at'][:16]} hold {players}: {x['verdict']} p95 {x['tick_p95_ms']}ms p99 {x['tick_p99_ms']}ms vis {x['visibility']}% {x['why']}")
        return 0

    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
