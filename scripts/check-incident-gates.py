#!/usr/bin/env python3
"""check-incident-gates: every incident invariant is mapped to a gate or a
declared no-gate verdict (docs/incident-gates.yml).

Reads the estate-registries incident aggregate (or --aggregate PATH).
Exit: 0 fully mapped, 1 unmapped invariants, 2 input missing.
"""
from __future__ import annotations
import argparse, json, pathlib, sys
import yaml

ES = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_AGG = pathlib.Path.home() / "dev/src/github.com/WyattAu/estate-registries/incidents/aggregate.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aggregate", type=pathlib.Path, default=DEFAULT_AGG)
    ap.add_argument("--map", type=pathlib.Path, default=ES / "docs/incident-gates.yml")
    args = ap.parse_args()
    if not args.aggregate.is_file():
        print(f"check-incident-gates: no aggregate at {args.aggregate}", file=sys.stderr)
        return 2
    data = json.load(open(args.aggregate)).get("data") or {}
    live = set((data.get("invariants") or {}).keys())
    mapping = (yaml.safe_load(args.map.read_text()) or {}).get("invariants") or {}
    unmapped = sorted(live - set(mapping))
    for inv in unmapped:
        print(f"UNMAPPED {inv} - incidents exist but no gate/no-gate verdict")
    for inv, spec in sorted(mapping.items()):
        if inv not in live:
            print(f"stale    {inv} - mapped but no live incidents (keep or prune)")
        else:
            verdict = spec.get("gate") or f"no-gate: {spec.get('no_gate', '?')[:60]}"
            print(f"mapped   {inv} -> {verdict}")
    print(f"\n{len(live)} live invariants, {len(unmapped)} unmapped")
    return 1 if unmapped else 0


if __name__ == "__main__":
    raise SystemExit(main())
