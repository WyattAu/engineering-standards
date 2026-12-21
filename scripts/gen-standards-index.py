#!/usr/bin/env python3
"""gen-standards-index: rewrite the `## Totals` table from the rows.

The rows are the source of truth; check-standards-index.py is the
authority on how they count. This script reuses its parser and audit
counts and only touches the Totals block, so a new row is followed by
one command instead of hand arithmetic.

Usage: gen-standards-index.py [--check]
Exit: 0 totals rewritten (or already current), 1 drift with --check.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = ROOT / "STANDARDS-INDEX.md"


def load_checker():
    spec = importlib.util.spec_from_file_location(
        "standards_index_checker", ROOT / "scripts/check-standards-index.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rewrite_totals(text: str, values: dict[str, int]) -> str:
    out, in_totals = [], False
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith("## Totals"):
            in_totals = True
        elif in_totals and stripped.startswith("## "):
            in_totals = False
        if in_totals and stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if len(cells) == 2 and cells[0] in values:
                line = "| %s | %d |\n" % (cells[0], values[cells[0]])
        out.append(line)
    return "".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when the totals are stale")
    args = ap.parse_args()

    m = load_checker()
    rows, totals = m.parse(INDEX)
    _, counts, _ = m.audit(ROOT, rows, {})
    values = {label: counts[key] for label, key in m.TOTAL_KEYS.items()}

    text = INDEX.read_text()
    new_text = rewrite_totals(text, values)
    drift = {
        label: (totals.get(label), value)
        for label, value in values.items()
        if str(totals.get(label)) != str(value)
    }
    if args.check:
        for label, (old, new) in drift.items():
            print(f"DRIFT {label}: {old} -> {new}")
        print(f"{len(drift)} stale total(s)")
        return 1 if drift else 0
    if new_text != text:
        INDEX.write_text(new_text)
        print(f"rewrote {len(drift)} total(s)")
    else:
        print("totals already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
