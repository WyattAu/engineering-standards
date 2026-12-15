#!/usr/bin/env python3
"""Self-test for check-build-time.py: budget grammar and pass/fail verdicts.

Every case builds a throwaway repo root (budgets/compile-time.toml plus a
cargo timings report with embedded UNIT_DATA) and runs the checker as a
subprocess, so the exit code is the one CI would see.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check-build-time.py"


def timing_html(units: list[dict]) -> str:
    return (
        "<html><body><script>\n"
        f"const UNIT_DATA = {json.dumps(units)};\n"
        "const UNIT_DATA_FILTERED = UNIT_DATA.filter(unit => unit.duration >= 0);\n"
        "</script></body></html>\n"
    )


def run_case(
    root: Path,
    budgets: str | None,
    units: list[dict] | None,
    *args: str,
    report_name: str = "cargo-timing-20261215T000000000Z-deadbeef.html",
) -> subprocess.CompletedProcess:
    if budgets is not None:
        path = root / "budgets" / "compile-time.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(budgets, encoding="utf-8")
    if units is not None:
        timings = root / "target" / "cargo-timings"
        timings.mkdir(parents=True, exist_ok=True)
        (timings / report_name).write_text(timing_html(units), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(CHECKER), "--cwd", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def unit(name: str, duration: float) -> dict:
    return {"name": name, "version": "0.1.0", "mode": "todo", "duration": duration}


CASES = [
    (
        "within budget passes",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 9.5)],
        (),
        0,
    ),
    (
        "exactly 10 percent over still passes (the rule is more than 10)",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 11.0)],
        (),
        0,
    ),
    (
        "11 percent over fails",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 11.1)],
        (),
        1,
    ),
    (
        "tolerance flag widens the gate",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 11.1)],
        ("--tolerance", "20"),
        0,
    ),
    (
        "units of one package are summed",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 6.0), unit("app", 5.1)],
        (),
        1,
    ),
    (
        "crates outside the budget are ignored",
        "[crates]\n\"app\" = 10.0\n",
        [unit("app", 1.0), unit("dependency", 900.0)],
        (),
        0,
    ),
    (
        "a fresh build has no units and measures nothing",
        "[crates]\n\"app\" = 10.0\n",
        [],
        (),
        0,
    ),
    (
        "no per-crate budgets is a no-op",
        "[crates]\n",
        [unit("app", 900.0)],
        (),
        0,
    ),
    (
        "malformed TOML is a usage error",
        "[crates\n\"app\" = 10.0\n",
        [unit("app", 1.0)],
        (),
        2,
    ),
    (
        "unknown table is a usage error",
        "[budgets]\n\"app\" = 10.0\n",
        [unit("app", 1.0)],
        (),
        2,
    ),
    (
        "non-numeric budget is a usage error",
        "[crates]\n\"app\" = \"fast\"\n",
        [unit("app", 1.0)],
        (),
        2,
    ),
    (
        "missing timings report is a usage error",
        "[crates]\n\"app\" = 10.0\n",
        None,
        (),
        2,
    ),
]


def main() -> int:
    failures = 0
    for label, budgets, units, args, expected in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_case(Path(tmp), budgets, units, *args)
        if result.returncode != expected:
            failures += 1
            print(f"FAIL {label}: expected exit {expected}, got {result.returncode}")
            print(result.stdout)
            print(result.stderr)

    # The newest report wins: an older failing report is ignored.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        timings = root / "target" / "cargo-timings"
        timings.mkdir(parents=True)
        old = timings / "cargo-timing-20260101T000000000Z-old.html"
        new = timings / "cargo-timing-20261215T000000000Z-new.html"
        old.write_text(timing_html([unit("app", 99.0)]), encoding="utf-8")
        new.write_text(timing_html([unit("app", 1.0)]), encoding="utf-8")
        os.utime(old, (1_000_000, 1_000_000))
        os.utime(new, (2_000_000, 2_000_000))
        budgets = root / "budgets" / "compile-time.toml"
        budgets.parent.mkdir(parents=True)
        budgets.write_text("[crates]\n\"app\" = 10.0\n", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(CHECKER), "--cwd", str(root)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            failures += 1
            print(f"FAIL newest report wins: expected exit 0, got {result.returncode}")
            print(result.stdout)
            print(result.stderr)

    if failures:
        print(f"check-build-time self-test: {failures} failure(s)")
        return 1
    print(f"check-build-time self-test: clean ({len(CASES) + 1} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
