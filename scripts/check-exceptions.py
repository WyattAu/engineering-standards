#!/usr/bin/env python3
"""check-exceptions: every declared CI exception still has something to excuse.

ci-audit-exceptions.yml says "remove the entry when the reason stops being
true". This runs the audit per declared repo and reports entries whose
codes no longer fire (stale - remove them) and entries whose checkout is
missing (unverifiable - skipped, never silently passed).

Usage: check-exceptions.py [--registry PATH] [--root DIR]
Exit: 0 register current, 1 stale entries, 2 input error.
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_ROOT = pathlib.Path.home() / "dev/src/github.com/WyattAu"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--registry", type=pathlib.Path, default=ROOT / "ci-audit-exceptions.yml")
    ap.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT)
    args = ap.parse_args()
    try:
        entries = (yaml.safe_load(args.registry.read_text()) or {}).get("exceptions") or []
    except (OSError, yaml.YAMLError) as exc:
        print(f"check-exceptions: {exc}", file=sys.stderr)
        return 2

    stale, unverifiable, ok = [], [], 0
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/ci-audit.py"), "--root", str(args.root)],
        capture_output=True, text=True,
    )
    live: dict[str, set[str]] = {}
    for line in proc.stdout.splitlines():
        if not any(f"[{sev}]" in line for sev in ("HIGH", "MED", "LOW")):
            continue
        sev = next(s for s in ("HIGH", "MED", "LOW") if f"[{s}]" in line)
        code, _, rest = line.split(f"[{sev}]", 1)[1].strip().partition(":")
        repo = rest.strip().split("/")[0].split(":")[0].strip()
        live.setdefault(repo, set()).add(code.strip())
    for e in entries:
        repo, codes = e.get("repo"), set(e.get("codes") or [])
        path = args.root / repo
        if not (path / ".github").is_dir():
            unverifiable.append(repo)
            continue
        gone = sorted(codes - live.get(repo, set()))
        if gone:
            stale.append((repo, gone))
        else:
            ok += 1

    for repo, gone in stale:
        print(f"STALE {repo}: {', '.join(gone)} no longer fires - remove the entry")
    for repo in unverifiable:
        print(f"UNVERIFIED {repo}: no checkout at {args.root / repo}")
    print(f"\n{ok} current, {len(stale)} stale, {len(unverifiable)} unverifiable")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
