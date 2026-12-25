#!/usr/bin/env python3
"""The A/B analyzer: the honest summary of the interleaved runs.

Reads the logs of abrun.sh (or any files), extracts the server's tick
lines, and reports per arm:

  - the runs kept and the runs excluded, with the reason
    (an incomplete run: the online count never reached 90% of the target;
     a VOID run: the bot itself overloaded)
  - the burst window (the first N tick lines: the join phase) and the
    whole run, as the median with the min-max range and n

The point is the discipline: no single number, no mixed arms, no run
silently dropped.

usage:
  abanalyze.py 'server-gov-*.log' 'server-pre-*.log' --target 10000
"""
import argparse
import glob
import re
import statistics
import sys

TICK = re.compile(
    r"^tick .*online (?P<online>\d+).*tick p50/p99/p999 (?P<p50>\d+)us/(?P<p99>\d+)us/(?P<p999>\d+)us"
)
VOID = re.compile(r"load generator overloaded")


def parse(path, burst):
    online, p50, p99 = [], [], []
    for line in open(path, errors="replace"):
        m = TICK.search(line)
        if m:
            online.append(int(m.group("online")))
            p50.append(int(m.group("p50")))
            p99.append(int(m.group("p99")))
    if not p50:
        return None
    n = min(burst, len(p50))
    return {
        "path": path,
        "max_online": max(online),
        "burst_p50": statistics.median(p50[:n]),
        "burst_p99": max(p99[:n]),
        "all_p50": statistics.median(p50),
        "all_p99": statistics.median(p99),
        "ticks": len(p50),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("patterns", nargs="+", help="the log globs, one per arm")
    ap.add_argument("--target", type=int, default=0, help="the player count the run aims at")
    ap.add_argument("--burst", type=int, default=20, help="the tick lines counted as the burst window")
    ap.add_argument("--bot-logs", default="", help="the bot log glob: the VOID verdict excludes its run")
    args = ap.parse_args()

    voided = set()
    for pat in filter(None, args.bot_logs.split(",")):
        for f in glob.glob(pat):
            if any(VOID.search(line) for line in open(f, errors="replace")):
                voided.add(f)

    for pat in args.patterns:
        files = sorted(glob.glob(pat))
        kept, excluded = [], []
        for f in files:
            r = parse(f, args.burst)
            if r is None:
                excluded.append((f, "no tick lines"))
                continue
            if args.target and r["max_online"] < args.target * 0.9:
                excluded.append((f, f"incomplete: max online {r['max_online']} < 90% of {args.target}"))
                continue
            # the bot log shares the run's suffix: <arm>-<i>
            suffix = f.rsplit("-", 1)[-1].split(".")[0]
            if any(v.endswith(f"-{suffix}.log") for v in voided):
                excluded.append((f, "VOID: the load generator overloaded"))
                continue
            kept.append(r)
        print(f"== {pat}: {len(kept)} kept, {len(excluded)} excluded")
        for f, why in excluded:
            print(f"   - {f}: {why}")
        if not kept:
            continue
        for key, label in (("burst_p99", "the burst window p99 (worst)"),
                           ("burst_p50", "the burst window p50 (median)"),
                           ("all_p99", "the whole run p99 (median)"),
                           ("all_p50", "the whole run p50 (median)")):
            vals = [r[key] for r in kept]
            print(f"   {label}: {statistics.median(vals):.0f}us  [{min(vals)}..{max(vals)}]  n={len(vals)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
