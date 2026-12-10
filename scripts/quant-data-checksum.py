#!/usr/bin/env python3
"""quant-data lifecycle: checksum manifest + verification for the
/fast/quant-data tree.

The compute volume (/fast) is the volatile-but-large store: tapes,
factors, catalogs. This tool writes a sha256 manifest and can verify
the tree against it later (drift = silent corruption or concurrent
writers).

Usage:
  quant-data-checksum.py --root /fast/quant-data --write   # manifest
  quant-data-checksum.py --root /fast/quant-data --verify  # check

The manifest is estate.data-enveloped (quant.data-manifest.v1) and
lives at <root>/MANIFEST.json.
"""
import argparse
import hashlib
import json
import pathlib
import sys

MANIFEST = "MANIFEST.json"


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root: pathlib.Path) -> dict[str, dict]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.name != MANIFEST and not p.name.startswith("."):
            out[str(p.relative_to(root))] = {
                "sha256": sha256(p),
                "size": p.stat().st_size,
            }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/fast/quant-data")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    manifest_path = root / MANIFEST

    if args.write:
        files = scan(root)
        env = {"fmt": "estate.data", "ver": 1, "kind": "quant.data-manifest.v1",
               "updatedAt": "2026-12-10T00:00:00Z",
               "data": {"root": str(root), "files": files,
                        "note": "lifecycle: tapes/catalogs are regenerable (ingest scripts "
                                "in tape-kit/factors-kit); hand-written files are precious. "
                                "Retention: keep all derived data, it is regenerable; "
                                "/fast has nofail mount, so nothing here may be "
                                "load-bearing for a running service."}}
        manifest_path.write_text(json.dumps(env, indent=1))
        total = sum(v["size"] for v in files.values())
        print(f"manifest written: {len(files)} files, {total/1e6:.1f} MB")
        return 0

    prev = json.loads(manifest_path.read_text())["data"]["files"]
    now = scan(root)
    missing = sorted(set(prev) - set(now))
    extra = sorted(set(now) - set(prev))
    changed = sorted(k for k in set(prev) & set(now) if prev[k]["sha256"] != now[k]["sha256"])
    print(f"manifest: {len(prev)} files | now: {len(now)}")
    for label, items in (("missing", missing), ("changed", changed), ("new", extra)):
        for i in items[:10]:
            print(f"  {label}: {i}")
        if len(items) > 10:
            print(f"  ... {len(items)-10} more {label}")
    ok = not (missing or changed)
    print("VERIFY PASS" if ok else "VERIFY FAIL (missing or changed files)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
