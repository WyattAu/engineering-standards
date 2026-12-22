#!/usr/bin/env python3
"""check-typosquat: watch crates.io for new names near estate crate names.

Pulls crates.io's recently-created crates and flags any whose name is
within edit distance 2 of an estate crate name (the typosquat vector:
a name close to a published kit is either a consumer's typo waiting to
happen or a deliberate ride-along). Network required; crates.io API
with the estate UA.

Usage: python3 scripts/check-typosquat.py [max-distance]
Exit 0 = no near-names found; 1 = at least one near-name (review list
printed; dispositions belong to the owner).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import urllib.request

UA = "estate-typosquat-watch (+https://github.com/WyattAu/engineering-standards)"
MANIFEST = pathlib.Path(__file__).resolve().parent.parent / "estate.yml"


def estate_names() -> list[str]:
    names = set(re.findall(r"^      - ([\w-]+)$", MANIFEST.read_text(), re.M))
    return sorted(n for n in names if len(n) >= 4)


def recent_crates(pages: int = 3) -> list[dict]:
    out: list[dict] = []
    for page in range(1, pages + 1):
        req = urllib.request.Request(
            f"https://crates.io/api/v1/crates?page={page}&per_page=100&sort=created",
            headers={"User-Agent": UA},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            out.extend(json.load(resp).get("crates", []))
    return out


def edit_distance(a: str, b: str, cap: int) -> int:
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def main() -> int:
    max_distance = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    names = estate_names()
    recent = recent_crates()
    hits: list[tuple[str, str, int]] = []
    for crate in recent:
        for name in names:
            distance = edit_distance(name, crate["name"], max_distance)
            if distance <= max_distance:
                hits.append((crate["name"], name, distance))
    print(f"typosquat: {len(recent)} recent crates vs {len(names)} estate names, "
          f"{len(hits)} near-name(s) at distance <= {max_distance}")
    for new_name, estate_name, distance in sorted(hits, key=lambda h: h[2]):
        print(f"  NEAR: crates.io '{new_name}' vs estate '{estate_name}' "
              f"(distance {distance})")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
