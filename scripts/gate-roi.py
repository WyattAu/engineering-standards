#!/usr/bin/env python3
"""gate-roi: which gates ever fire, from the ci-audit history ledger.

A gate that never fires is a cost with no return; one that keeps firing is
under-invested in. Reads docs/metrics/ci-audit-history.jsonl.

Usage: gate-roi.py [--ledger PATH]
"""
from __future__ import annotations
import argparse, json, pathlib

DEFAULT = pathlib.Path(__file__).resolve().parents[1] / "docs/metrics/ci-audit-history.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", type=pathlib.Path, default=DEFAULT)
    args = ap.parse_args()
    rows = [json.loads(l) for l in args.ledger.read_text().splitlines() if l.strip()]
    if not rows:
        print("gate-roi: empty ledger")
        return 0
    codes: dict[str, list[int]] = {}
    for r in rows:
        for code, n in (r.get("by_code") or {}).items():
            codes.setdefault(code, []).append(n)
    print(f"{len(rows)} scan(s), {rows[0]['date']} .. {rows[-1]['date']}\n")
    print(f"{'gate':<24}{'fired':>6}{'max':>5}{'now':>5}")
    for code, series in sorted(codes.items(), key=lambda kv: -max(kv[1])):
        print(f"{code:<24}{len(series):>6}{max(series):>5}{series[-1]:>5}")
    never = {"ci-kit-pin", "ci-secrets-inline", "ci-permissions", "ci-cache", "ci-timeout", "ci-consumption"} - set(codes)
    if never:
        print(f"\nnever fired: {', '.join(sorted(never))} (retire or keep as insurance?)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
