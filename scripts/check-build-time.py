#!/usr/bin/env python3
"""Gate per-crate compile time against budgets/compile-time.toml (MS-14).

`cargo build --timings` writes an HTML report whose unit data is embedded as
JSON (`const UNIT_DATA = [...];`). This script reads the newest report, sums
each package's unit durations, and compares them with the per-crate seconds
declared in the budget file. A crate fails when it exceeds its budget by more
than --tolerance percent (default 10).

    python3 check-build-time.py --cwd .
    python3 check-build-time.py --timings target/cargo-timings --tolerance 20

Budget file grammar:

    [crates]
    "ds-arena" = 12.0

Only `[crates]` is accepted; every value is a positive number of seconds.
Fresh units are absent from the report (an empty UNIT_DATA means everything
was cached), so the CI job builds in a throwaway target directory: a warm
build would pass this gate without measuring anything.

Exit codes: 0 clean (or nothing measured), 1 over budget, 2 usage error
(missing or malformed budget file, unreadable timing report).
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

UNIT_MARKER = "const UNIT_DATA = "


class ConfigError(Exception):
    """A budget file or timing report that cannot be used as given."""


def load_budgets(path: Path) -> dict[str, float]:
    """Parse the budget file into {crate: seconds}, rejecting anything else."""
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ConfigError(f"cannot read budget file {path}: {error}") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{path}: malformed TOML: {error}") from error

    unknown = sorted(set(raw) - {"crates"})
    if unknown:
        raise ConfigError(f"{path}: unknown table(s) {unknown}; only [crates] is defined")
    table = raw.get("crates", {})
    if not isinstance(table, dict):
        raise ConfigError(f"{path}: [crates] must be a table")

    budgets: dict[str, float] = {}
    for name, value in table.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"{path}: {name!r} must be a number of seconds, got {value!r}")
        if value <= 0:
            raise ConfigError(f"{path}: {name!r} must be positive, got {value}")
        budgets[name] = float(value)
    return budgets


def newest_timing_report(timings: Path) -> Path:
    """The newest cargo-timing-*.html under a directory (or the file itself)."""
    if timings.is_file():
        return timings
    if not timings.is_dir():
        raise ConfigError(f"no timings at {timings}; run `cargo build --timings` first")
    reports = [
        path
        for path in timings.glob("cargo-timing-*.html")
        if path.name != "cargo-timing.html"
    ]
    if not reports:
        raise ConfigError(f"no cargo-timing-*.html under {timings}; run `cargo build --timings` first")
    return max(reports, key=lambda path: path.stat().st_mtime_ns)


def parse_unit_data(html: str) -> list[dict]:
    """Extract UNIT_DATA from a cargo timings report (JSON embedded in HTML)."""
    index = html.find(UNIT_MARKER)
    if index < 0:
        raise ConfigError("timing report has no UNIT_DATA block; is this a cargo --timings report?")
    start = index + len(UNIT_MARKER)
    try:
        data, _ = json.JSONDecoder().raw_decode(html[start:])
    except json.JSONDecodeError as error:
        raise ConfigError(f"UNIT_DATA is not valid JSON: {error}") from error
    if not isinstance(data, list):
        raise ConfigError("UNIT_DATA is not a list")
    return data


def unit_durations(units: list[dict]) -> dict[str, float]:
    """Sum every unit's duration per package name.

    A package compiles as several units (build script, proc-macro, lib);
    the budget is the package's total, so they add up. Entries without a
    numeric duration are ignored rather than guessed.
    """
    totals: dict[str, float] = {}
    for unit in units:
        if not isinstance(unit, dict):
            continue
        name = unit.get("name")
        duration = unit.get("duration")
        if not isinstance(name, str) or isinstance(duration, bool) or not isinstance(duration, (int, float)):
            continue
        totals[name] = totals.get(name, 0.0) + float(duration)
    return totals


def evaluate(
    budgets: dict[str, float], measured: dict[str, float], tolerance: float
) -> list[dict]:
    """One row per budgeted crate: ok, over, or missing from the report."""
    rows = []
    for name in sorted(budgets):
        budget = budgets[name]
        actual = measured.get(name)
        if actual is None:
            rows.append({"crate": name, "budget": budget, "measured": None, "status": "missing"})
            continue
        limit = budget * (1.0 + tolerance / 100.0)
        rows.append(
            {
                "crate": name,
                "budget": budget,
                "measured": actual,
                "status": "over" if actual > limit else "ok",
            }
        )
    return rows


def render(rows: list[dict], tolerance: float) -> None:
    print(f"compile-time budget (tolerance {tolerance:g}%):")
    print(f"{'crate':<32} {'budget':>9} {'measured':>9}  verdict")
    for row in rows:
        if row["status"] == "missing":
            print(f"{row['crate']:<32} {row['budget']:>9.2f} {'-':>9}  not built (ignored)")
            continue
        delta = (row["measured"] / row["budget"] - 1.0) * 100.0
        verdict = "OVER" if row["status"] == "over" else "ok"
        print(
            f"{row['crate']:<32} {row['budget']:>9.2f} {row['measured']:>9.2f}  "
            f"{verdict} ({delta:+.1f}%)"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cwd", type=Path, default=Path("."), help="repo root (default: .)")
    parser.add_argument(
        "--budgets",
        type=Path,
        default=None,
        help="budget file (default: <cwd>/budgets/compile-time.toml)",
    )
    parser.add_argument(
        "--timings",
        type=Path,
        default=None,
        help="cargo timings report or directory (default: <cwd>/target/cargo-timings)",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=10.0,
        help="percent over budget before a crate fails (default: 10)",
    )
    args = parser.parse_args(argv)

    budgets_path = args.budgets or args.cwd / "budgets" / "compile-time.toml"
    timings_path = args.timings or args.cwd / "target" / "cargo-timings"

    try:
        budgets = load_budgets(budgets_path)
        if not budgets:
            print(f"check-build-time: no per-crate budgets in {budgets_path}; nothing to gate")
            return 0
        report = newest_timing_report(timings_path)
        units = parse_unit_data(report.read_text(encoding="utf-8", errors="replace"))
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    measured = unit_durations(units)
    if not measured:
        print(
            f"check-build-time: {report.name} has no units (everything was fresh); "
            "nothing measured, rebuild in a clean target directory"
        )
        return 0

    rows = evaluate(budgets, measured, args.tolerance)
    render(rows, args.tolerance)
    over = [row for row in rows if row["status"] == "over"]
    if over:
        print(f"check-build-time: {len(over)} crate(s) over budget", file=sys.stderr)
        return 1
    print("check-build-time: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
