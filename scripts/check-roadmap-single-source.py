#!/usr/bin/env python3
"""Check that the roadmap docs have exactly one ACTIVE forward plan per domain.

A roadmap is a single source of truth per concern (OMNI-CORE contract). When
several forward documents claim authority at once, every plan silently
disagrees with every other. This check makes the rule mechanical: each
docs/ROADMAP*.md file declares a status line, and the set of statuses must be
coherent.

Declared statuses (first line of the file, exact forms):

    Status: ACTIVE (<domain>)          one per domain, e.g. (estate), (quant)
    Status: SUPERSEDED by <path>        <path> must exist
    Status: ARCHIVED                   kept for the record only
    Status: LEDGER                     the historical program record

Exits 0 when coherent, 1 otherwise (one finding per offending file).
"""

import re
import sys
from pathlib import Path

STATUS_RE = re.compile(
    r"^Status:\s*(ACTIVE\s+\((?P<domain>[a-z][a-z0-9-]*)\)"
    r"|SUPERSEDED\s+by\s+(?P<target>\S+)"
    r"|ARCHIVED|LEDGER)\s*$"
)
ROADMAP_GLOB = "ROADMAP*.md"


def check(root: Path) -> list[str]:
    findings: list[str] = []
    active: dict[str, str] = {}
    ledgers = 0
    docs = sorted((root / "docs").glob(ROADMAP_GLOB))
    docs += sorted(p for p in [root / "ROADMAP.md"] if p.exists())
    if not docs:
        return [f"no roadmap documents found under {root / 'docs'}"]
    for doc in docs:
        rel = doc.relative_to(root)
        first = next((l.strip() for l in doc.read_text().splitlines() if l.strip()), "")
        m = STATUS_RE.match(first)
        if not m:
            findings.append(f"{rel}: missing or malformed status line: {first[:60]!r}")
            continue
        if m.group("domain"):
            domain = m.group("domain")
            if domain in active:
                findings.append(
                    f"{rel}: ACTIVE ({domain}) collides with {active[domain]}"
                    f" (one active forward plan per domain)"
                )
            else:
                active[domain] = str(rel)
        elif m.group("target"):
            target = m.group("target")
            if not (root / target).exists():
                findings.append(f"{rel}: SUPERSEDED by missing file {target}")
        elif "LEDGER" in first:
            ledgers += 1
            if ledgers > 1:
                findings.append(f"{rel}: a second LEDGER document exists")
    if not active:
        findings.append("no ACTIVE forward roadmap exists")
    return findings


def main() -> int:
    root = Path(".")
    if len(sys.argv) > 1:
        root = Path(sys.argv[1])
    findings = check(root)
    for f in findings:
        print(f"FAIL {f}")
    if findings:
        return 1
    print("roadmap single-source: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
