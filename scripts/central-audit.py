#!/usr/bin/env python3
"""central-audit: run every estate audit into one verdict.

Per the 2026-12-09 decision: a central audit alongside separate ones.
This runs each audit as a subprocess, keeps their individual verdicts,
and prints one table. Exit non-zero if ANY audit fails.

Audits:
  estate-audit   content truth: manifest, pins, crates.io, liveness,
                 docs tiers, adoption (includes estate-yaml-lint)
  ops-audit      operational truth: deploy plumbing, keys health,
                 CF Pages freshness, estate.data envelope

Usage:
  central-audit.py [--fast] [--skip estate-audit,ops-audit]
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fast", action="store_true", help="ops-audit: skip remote checks")
    ap.add_argument("--skip", default="", help="comma-separated audit names to skip")
    args = ap.parse_args()
    skip = {s.strip() for s in args.skip.split(",") if s.strip()}

    audits = [
        ("estate-audit", [sys.executable, str(HERE / "estate-audit.py")], 900),
        ("ops-audit", [sys.executable, str(HERE / "ops-audit.py")] + (["--fast"] if args.fast else []), 900),
    ]

    results = []
    for name, cmd, timeout in audits:
        if name in skip:
            results.append((name, "SKIP", 0, "", 0.0))
            continue
        t0 = time.time()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            code, tail = r.returncode, (r.stdout + r.stderr).strip().splitlines()[-3:]
        except subprocess.TimeoutExpired:
            code, tail = 124, ["timed out"]
        results.append((name, "PASS" if code == 0 else "FAIL", code, tail, time.time() - t0))

    print("== central audit ==")
    overall = 0
    for name, verdict, code, tail, secs in results:
        marker = {"PASS": "ok", "FAIL": "FAIL", "SKIP": "-"}.get(verdict, "?")
        print(f"  {verdict:>4}  {name:<14} exit={code:<4} {secs:5.1f}s")
        if verdict == "FAIL":
            overall = 1
            for line in tail:
                print(f"          | {line}")
    print(f"\nOVERALL: {'PASS' if overall == 0 else 'FAIL'}")
    return overall


if __name__ == "__main__":
    sys.exit(main())
