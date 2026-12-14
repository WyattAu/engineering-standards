#!/usr/bin/env python3
"""Append one line of CI-CORE estate metrics to docs/metrics/ci-audit-history.jsonl.

Run after a `ci-audit.py --exclude-forks --json` scan; the line is the trend
record the roadmap needs to prove (or refute) the reclaimed-minutes claim.

Usage:
  ci-audit.py --exclude-forks --json | ci-audit-trend.py
  ci-audit-trend.py --file scan.json [--ledger docs/metrics/ci-audit-history.jsonl]
Exit: 0 appended, 2 bad input.
"""
from __future__ import annotations
import argparse, json, pathlib, subprocess, sys
from collections import Counter
from datetime import date

DEFAULT_LEDGER = pathlib.Path(__file__).resolve().parents[1] / "docs/metrics/ci-audit-history.jsonl"


def summarize(scan: dict) -> dict:
    by_code = Counter(f["code"] for r in scan.get("results", []) for f in r.get("findings", []))
    return {
        "date": date.today().isoformat(),
        "repos": scan.get("repos"),
        "dirty_repos": scan.get("dirty_repos"),
        "high": scan.get("high"),
        "med": scan.get("med"),
        "by_code": dict(sorted(by_code.items())),
        "commit": subprocess.run(["git", "-C", str(pathlib.Path.cwd()), "rev-parse", "--short", "HEAD"],
                                 capture_output=True, text=True).stdout.strip() or None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--file", type=pathlib.Path, help="scan JSON (default: stdin)")
    ap.add_argument("--ledger", type=pathlib.Path, default=DEFAULT_LEDGER)
    args = ap.parse_args()
    try:
        raw = args.file.read_text() if args.file else sys.stdin.read()
        scan = json.loads(raw)
        assert isinstance(scan, dict) and "results" in scan
    except (OSError, ValueError, AssertionError) as exc:
        print(f"ci-audit-trend: bad scan input: {exc}", file=sys.stderr)
        return 2
    line = summarize(scan)
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with args.ledger.open("a") as fh:
        fh.write(json.dumps(line, sort_keys=True) + "\n")
    print(f"appended: {line['date']} repos={line['repos']} dirty={line['dirty_repos']} "
          f"high={line['high']} med={line['med']} -> {args.ledger}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
