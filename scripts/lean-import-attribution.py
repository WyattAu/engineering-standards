#!/usr/bin/env python3
"""lean-import-attribution: report imports that cite nothing declared in them.

For every module and every direct import, count the declarations the
importing module textually references that the imported module declares
directly. An import with zero direct hits is a *candidate* for removal or
narrowing, not a verdict:

  - a hit can be a comment mention (the report is a lead, not a proof);
  - an import with zero hits may still provide names transitively (Lean
    has no per-import namespace), so removal must be verified by a build.

The tool is deliberately static: it needs no Lean toolchain, so it runs
anywhere, and it never edits a file.

Usage:
    lean-import-attribution.py --pkg DIR [--json] [--limit N]
Exit codes: 0 always (a report), 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DECL_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+)?(?:protected\s+)?"
    r"(?:noncomputable\s+)?(?:partial\s+)?(?:unsafe\s+)?"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|instance|opaque)\s+"
    r"([A-Za-z0-9_']+)")
IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_.'!]+)")
SKIP_DIRS = {".lake", ".git", "build", "target"}


def discover(pkg: Path) -> dict[str, Path]:
    mods: dict[str, Path] = {}
    for p in pkg.rglob("*.lean"):
        parts = p.relative_to(pkg).parts
        if any(x.startswith(".") or x in SKIP_DIRS for x in parts):
            continue
        mods[".".join(p.relative_to(pkg).with_suffix("").parts)] = p
    return mods


def main() -> int:
    ap = argparse.ArgumentParser(description="Lean import attribution report")
    ap.add_argument("--pkg", default=".", help="Lean package directory")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=20, help="rows to print")
    args = ap.parse_args()

    pkg = Path(args.pkg).resolve()
    if not pkg.is_dir():
        print(f"lean-import-attribution: not a directory: {pkg}", file=sys.stderr)
        return 2
    mods = discover(pkg)
    if not mods:
        print(f"lean-import-attribution: no Lean files under {pkg}", file=sys.stderr)
        return 2

    decls: dict[str, set[str]] = {}
    imports: dict[str, list[str]] = {}
    for name, path in mods.items():
        text = path.read_text(errors="replace")
        decls[name] = {m.group(2) for l in text.splitlines() if (m := DECL_RE.match(l))}
        imports[name] = [m.group(1) for l in text.splitlines()
                         if (m := IMPORT_RE.match(l)) and m.group(1) in mods]

    rows = []
    for name, targets in imports.items():
        body = mods[name].read_text(errors="replace")
        for t in targets:
            direct = decls.get(t, set())
            hits = sorted(d for d in direct if re.search(rf"\b{re.escape(d)}\b", body))
            if not hits:
                rows.append({"module": name, "import": t,
                             "declared": len(direct)})
    rows.sort(key=lambda r: (-r["declared"], r["module"], r["import"]))

    if args.json:
        print(json.dumps({"package": pkg.name, "candidates": rows}, indent=2))
    else:
        total_edges = sum(len(v) for v in imports.values())
        print(f"package {pkg.name}: {len(rows)} of {total_edges} direct import "
              f"edges cite nothing declared in the imported module")
        for r in rows[:args.limit]:
            print(f"  {r['module']:<50} -> {r['import']:<45} ({r['declared']} decls)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
