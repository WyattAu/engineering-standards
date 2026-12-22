#!/usr/bin/env python3
"""check-secrets-hygiene: key material lives in 0700 dirs as 0600 files.

Checks directories that hold credentials (estate key-file pattern) for
over-broad modes. Reports paths and modes only - it never opens a file,
so it cannot leak a value into a log. Missing directories are skipped:
hosts that do not carry a secret surface are not a finding. `*.pub`
files are public keys and may be world-readable.

Usage: check-secrets-hygiene.py [--dir DIR ...] [--json]
Exit: 0 clean, 1 findings, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import stat
import sys

DEFAULTS = [pathlib.Path.home() / ".config/opencode/keys"]


def scan(root: pathlib.Path) -> list[dict]:
    findings: list[dict] = []
    if not root.is_dir():
        return findings
    dirmode = stat.S_IMODE(root.stat().st_mode)
    if dirmode & 0o077:
        findings.append({"path": str(root), "kind": "dir", "mode": oct(dirmode),
                         "expected": "0o700"})
    for f in sorted(root.iterdir()):
        if not f.is_file() or f.name.endswith((".pub", ".md", ".txt")):
            continue
        mode = stat.S_IMODE(f.stat().st_mode)
        if mode & 0o077:
            findings.append({"path": str(f), "kind": "file", "mode": oct(mode),
                             "expected": "0o600"})
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", action="append", default=None,
                    help="directory holding key files (repeatable; defaults to the estate key dir)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    roots = [pathlib.Path(d) for d in args.dir] if args.dir else DEFAULTS
    findings = [f for root in roots for f in scan(root)]
    if args.json:
        print(json.dumps(findings, indent=1))
    else:
        for f in findings:
            print(f"{f['kind']:4s} {f['path']}: mode {f['mode']}, expected {f['expected']}")
        print(f"\n{len(findings)} broad-mode finding(s) across {len(roots)} dir(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
