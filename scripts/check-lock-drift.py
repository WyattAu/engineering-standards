#!/usr/bin/env python3
"""check-lock-drift — gate on prerelease drift in Cargo.lock (D-3xx).

The incident class: a full `cargo generate-lockfile` re-resolves the
whole graph and silently moves prerelease dependencies (alpha -> alpha+)
that `^`/`~` requirements consider compatible. That broke
`mail-sync-kit 0.1.2` against `imap-types 2.0.0-alpha.8` twice in one
day (estate-integration, 2026-11-29/30) — a compile break in an
*unrelated* estate crate, surfacing from this repo's own lockfile.

What this gate flags, vs a recorded baseline:
  - any package whose version MOVED between prerelease families
    (alpha -> alpha+ counts: `^` requirements accept them, so lockfile
    refreshes introduce them silently);
  - any package moving stable -> prerelease;
  - any NEW package at a prerelease version.
Stable -> stable minor/patch moves are NOT flagged (that is ordinary
maintenance, covered by cargo deny/semver-checks).

Usage:
  python3 check-lock-drift.py --lock Cargo.lock --baseline drift.json
  python3 check-lock-drift.py --lock Cargo.lock --baseline drift.json \
      --update-baseline   # record current state, exit 0

The baseline file is durable state: it uses the estate.data v1
envelope via datafmt (AGENTS.md mandate).
"""
import argparse
import sys
from pathlib import Path

import datafmt

BASELINE_KIND = "engineering-standards.lock-drift-baseline"


def _loud(msg: str) -> None:
    print(f"[lock-drift] LOUD: {msg}", file=sys.stderr)


def is_prerelease(version: str) -> bool:
    """True when `version` carries a prerelease suffix per SemVer
    (`-alpha.4`, `-rc.1`, ...) — the family `^` requirements silently
    move within."""
    core = version.split("+", 1)[0]  # strip build metadata
    return "-" in core


def parse_lock(lock_path: Path) -> dict[str, str]:
    """Extract {package: version} from a Cargo.lock (tomllib)."""
    import tomllib

    with open(lock_path, "rb") as fh:
        data = tomllib.load(fh)
    # a name can hold several versions (different requirements in the
    # graph): store them sorted, pipe-joined, so the value is
    # deterministic and comparable
    per_name: dict[str, list[str]] = {}
    for pkg in data.get("package", []):
        per_name.setdefault(pkg["name"], []).append(pkg["version"])
    return {
        name: "|".join(sorted(versions)) for name, versions in per_name.items()
    }


def findings(old: dict[str, str], new: dict[str, str]) -> list[str]:
    out: list[str] = []
    for name, new_versions in sorted(new.items()):
        old_versions = old.get(name)
        if old_versions is None:
            if any(is_prerelease(v) for v in new_versions.split("|")):
                out.append(
                    f"NEW prerelease package {name} {new_versions}"
                )
            continue
        if new_versions != old_versions and (
            any(is_prerelease(v) for v in new_versions.split("|"))
            or any(is_prerelease(v) for v in old_versions.split("|"))
        ):
            out.append(f"{name}: {old_versions} -> {new_versions}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", required=True, help="Cargo.lock path")
    parser.add_argument("--baseline", required=True, help="baseline JSON path")
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="record current state, exit 0",
    )
    args = parser.parse_args()

    lock_path = Path(args.lock)
    baseline_path = Path(args.baseline)
    current = parse_lock(lock_path)

    if args.update_baseline:
        datafmt.save(str(baseline_path), BASELINE_KIND, current)
        print(f"lock-drift baseline recorded: {len(current)} packages")
        return 0

    baseline = datafmt.load(str(baseline_path), BASELINE_KIND, default={})
    if not isinstance(baseline, dict) or not baseline:
        _loud(f"{baseline_path}: no usable baseline — run --update-baseline "
              "once to record the green state, then commit it")
        return 1

    found = findings(baseline, current)
    if found:
        for f in found:
            print(f"PRERELEASE DRIFT: {f}", file=sys.stderr)
        print(
            f"lock-drift: {len(found)} prerelease move(s) vs baseline. "
            "If intended, run --update-baseline and commit the baseline "
            "change with the dependency bump.",
            file=sys.stderr,
        )
        return 1
    print(f"lock-drift: clean ({len(current)} packages, no prerelease moves)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
