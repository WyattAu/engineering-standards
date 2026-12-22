#!/usr/bin/env python3
"""estate-health-history: append today's audit record to the JSONL history.

Estate-health time series (the telemetry behind trend review): one
record per date, idempotent (re-running replaces today's record), every
number derived from the same audit functions the gate uses - no
parallel accounting. History file: estate-health-history.jsonl
(append-only in spirit; same-date correction is the documented
exception).

Usage:
  python3 scripts/estate-health-history.py            # from cache
  python3 scripts/estate-health-history.py --json     # print record
Requires the offline cache (run estate-audit.py once without
--offline first); never touches the network.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
HISTORY = ROOT / "estate-health-history.jsonl"

_SPEC = importlib.util.spec_from_file_location(
    "estate_audit", HERE / "estate-audit.py"
)
estate_audit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(estate_audit)


def build_record(cache: dict) -> dict:
    """Derive today's health record from the offline cache.

    Reuses estate-audit's own audit() so the history and the gate can
    never disagree about what a number means.
    """
    import yaml  # estate-audit already required it; safe here

    man = estate_audit.Manifest(estate_audit.MANIFEST)
    repos = cache["repos"]
    crates = cache["crates"]
    pins = cache["pins"]
    tiers, tier_strays = estate_audit.load_tiers()
    dev_tree = estate_audit.scan_dev_tree(estate_audit.DEV_ROOT)
    adoption = (
        estate_audit.adoption(man, crates, dev_tree, tiers) if dev_tree else None
    )
    findings = estate_audit.audit(man, repos, crates, pins, adoption, tier_strays)
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["kind"]] = counts.get(f["kind"], 0) + 1
    record = {
        "date": dt.datetime.now(dt.UTC).date().isoformat(),
        "repos": len(man.repos),
        "crates_published": len(crates),
        "adoption_ratio": (adoption or {}).get("ratio"),
    }
    record.update({f"findings_{k}": v for k, v in sorted(counts.items())})
    return record


def merge_history(existing_lines: list[str], record: dict) -> list[str]:
    """Idempotent per date: keep other dates' records, replace today's,
    keep the file sorted by date. Pure; the self-test pins it."""
    today = record["date"]
    kept = [
        line
        for line in existing_lines
        if line.strip() and json.loads(line).get("date") != today
    ]
    kept.append(json.dumps(record, sort_keys=True))
    kept.sort(key=lambda line: json.loads(line)["date"])
    return kept


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="print the record only")
    args = ap.parse_args()

    cache_data = estate_audit.load_cache()
    if not cache_data:
        print("no audit cache; run estate-audit.py (online) first", file=sys.stderr)
        return 2
    cache = (
        cache_data.get("data", cache_data)
        if isinstance(cache_data, dict) and "data" in cache_data
        else cache_data
    )
    record = build_record(cache)

    line = json.dumps(record, sort_keys=True)
    if args.json:
        print(line)
        return 0

    # Idempotent per date: drop any existing record for today, then
    # append (the file stays sorted by date).
    today = record["date"]
    kept = merge_history(HISTORY.read_text().splitlines() if HISTORY.exists() else [], record)
    HISTORY.write_text("\n".join(kept) + "\n")
    print(f"history: recorded {today} ({len(kept)} dates total)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
