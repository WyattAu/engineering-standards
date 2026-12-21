#!/usr/bin/env python3
"""check-gate-help: every argparse gate declares Usage and Exit contracts.

A gate that cannot say what it exits on is not reviewable from its --help.
This is a ratchet: docs/gate-help-baseline.txt lists the scripts that
predate the rule; the list may only shrink. A new argparse script without
both lines fails.

Usage: check-gate-help.py [--update-baseline]
Exit: 0 clean or ratcheted, 1 new violation, 2 usage error.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/gate-help-baseline.txt"


def violators() -> list[str]:
    out = []
    for script in sorted((ROOT / "scripts").glob("*.py")):
        text = script.read_text(errors="replace")
        if "argparse" not in text:
            continue
        head = text[: text.find('"""', text.find('"""') + 3)] if '"""' in text else text
        if "Usage:" not in head or "Exit:" not in head:
            out.append(script.name)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--update-baseline", action="store_true",
                    help="record the current violators (only shrink by hand)")
    args = ap.parse_args()

    current = violators()
    if args.update_baseline:
        BASELINE.write_text("".join(f"{n}\n" for n in current))
        print(f"baseline written: {len(current)} script(s)")
        return 0

    baseline = set(BASELINE.read_text().split()) if BASELINE.is_file() else set()
    new = [n for n in current if n not in baseline]
    fixed = sorted(baseline - set(current))
    for name in new:
        print(f"FAIL {name}: argparse gate without Usage:/Exit: in its docstring")
    for name in fixed:
        print(f"note {name}: now compliant - remove it from {BASELINE.name}")
    print(f"\n{len(current)} violating script(s), baseline {len(baseline)}, new {len(new)}")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
