#!/usr/bin/env python3
"""ci-audit-diff: report only NEW findings between two ci-audit scans.

Usage: ci-audit-diff.py BEFORE.json AFTER.json [--json]
Exit: 0 no new findings, 1 new findings, 2 bad input.
"""
from __future__ import annotations
import json, sys


def by_repo(scan: dict) -> dict[str, set[str]]:
    return {r["repo"]: {f["code"] for f in r.get("findings", [])}
            for r in scan.get("results", [])}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if len(args) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        before = by_repo(json.load(open(args[0])))
        after = by_repo(json.load(open(args[1])))
    except (OSError, ValueError, KeyError) as exc:
        print(f"ci-audit-diff: {exc}", file=sys.stderr)
        return 2
    report = []
    for repo, codes in sorted(after.items()):
        new = sorted(codes - before.get(repo, set()))
        resolved = sorted(before.get(repo, set()) - codes)
        if new or resolved:
            report.append({"repo": repo, "new": new, "resolved": resolved})
    if as_json:
        print(json.dumps(report, indent=1))
    else:
        for r in report:
            if r["new"]:
                print(f"NEW      {r['repo']}: {', '.join(r['new'])}")
            if r["resolved"]:
                print(f"resolved {r['repo']}: {', '.join(r['resolved'])}")
    new_count = sum(len(r["new"]) for r in report)
    if not as_json:
        print(f"\n{new_count} new, {sum(len(r['resolved']) for r in report)} resolved")
    return 1 if new_count else 0


if __name__ == "__main__":
    sys.exit(main())
