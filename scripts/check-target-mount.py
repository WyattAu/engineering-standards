#!/usr/bin/env python3
"""check-target-mount: ~/.cache/cargo-target must be the /fast bind mount.

A real directory reappearing there is a regression (inc-cargo-target-real-dir-
regression): it silently moves 100+ GB of build state onto the boot drive.

Usage: check-target-mount.py [--path P] [--expect SOURCE] [--json]
Exit: 0 ok, 1 regression, 2 path missing.
"""
from __future__ import annotations
import argparse, json, os, pathlib


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default=str(pathlib.Path.home() / ".cache/cargo-target"))
    ap.add_argument("--expect", default="/fast/cargo-target")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    p = pathlib.Path(args.path)
    if not p.exists():
        print(f"check-target-mount: {p} does not exist", file=__import__("sys").stderr)
        return 2
    is_mount = os.path.ismount(p)
    real = os.path.realpath(p)
    ok = is_mount or real == os.path.realpath(args.expect)
    result = {"path": str(p), "is_mount": is_mount, "resolves_to": real,
              "expected": args.expect, "ok": ok}
    if args.json:
        print(json.dumps(result))
    else:
        print(("OK   " if ok else "FAIL ") + f"{p} -> {real} (mount={is_mount})")
        if not ok:
            print(f"expected a mount of {args.expect}; a real dir here moves build state to the boot drive")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
