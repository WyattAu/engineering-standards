#!/usr/bin/env python3
"""Syntax-check *.budget files in a repo (roadmap M-5/M-6, ADR-0022).

Mirrors alloc-kit's parse_budget_file rules exactly; this is the CI-side
gate that fails a PR the moment a budget file is malformed, before any
Rust test gets a chance to be confusing:

    python3 check-budgets.py --cwd .

Line grammar: `name max_allocs=<n> max_live_bytes=<n>` per line, `#`
comments, blank lines allowed, at least one cap key required (a capless
budget is a typo, not a placeholder; explicit usize::MAX is the documented
uncapped form). Exit 1 on any malformed line.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LINE = re.compile(r"^(\S+)\s+(.+)$")
KV = re.compile(r"^(max_allocs|max_live_bytes)=(\d+)$")


def parse_budget_lines(text: str, source: str) -> list[str]:
    """Return error strings; empty list means the file is well-formed."""
    errors: list[str] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            errors.append(f"{source}:{idx}: expected 'name key=value...'")
            continue
        name, rest = m.group(1), m.group(2)
        saw_key = False
        for kv in rest.split():
            if not KV.match(kv):
                errors.append(f"{source}:{idx}: '{kv}' is not a valid cap (max_allocs=<n>|max_live_bytes=<n>)")
            else:
                saw_key = True
        if saw_key is False:
            errors.append(f"{source}:{idx}: '{name}' sets no caps")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cwd", default=".", help="repo root to scan")
    args = parser.parse_args()

    root = Path(args.cwd)
    files = sorted(root.glob("**/*.budget"))
    if not files:
        print("check-budgets: no *.budget files found; nothing to gate")
        return 0

    errors: list[str] = []
    for path in files:
        rel = path.relative_to(root)
        errors.extend(parse_budget_lines(path.read_text(encoding="utf-8"), str(rel)))

    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    print(f"check-budgets: clean ({len(files)} file(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
