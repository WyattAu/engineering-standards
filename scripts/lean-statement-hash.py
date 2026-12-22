#!/usr/bin/env python3
"""lean-statement-hash: hash declaration statements, detect interface drift.

A proof edit may change anything below `:=`. A statement edit changes the
claim and must be visible. This tool hashes the statement part of every
declaration (from its keyword to the start of the body, comments and
whitespace normalized) and compares the result with a committed manifest:

    lean-statement-hash.py --pkg DIR --manifest lean-statement-manifest.json
    lean-statement-hash.py --pkg DIR --check lean-statement-manifest.json

The manifest is an estate data envelope (fmt/ver/kind/updated_at/data) so
a file of one kind is never loaded as another.

No Lean toolchain is needed: the statement is source text, so the check
runs anywhere, including hosts where Lean is not allowed.

Exit codes: 0 clean or manifest written, 1 drift, 2 usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DECL_RE = re.compile(
    r"^(?:@\[[^\]]*\]\s*)*"
    r"(?:(?:private|protected|noncomputable|partial|unsafe)\s+)*"
    r"(?P<kind>theorem|lemma|def|abbrev|structure|inductive|class|instance|opaque)"
    r"\s+(?P<name>[A-Za-z0-9_']+)")
BLOCK_RE = re.compile(r"^(?P<kind>structure|inductive|class|instance)\b")
OPEN = "([{⟨"
CLOSE = ")]}⟩"
SKIP_DIRS = {".lake", ".git", "build", "target"}
KIND = "lean-pkg.statement-manifest"


def code_only(line: str, block: bool, in_string: bool) -> tuple[str, bool, bool]:
    """Strip comments and string contents. Returns (code, block, in_string)."""
    out = []
    i = 0
    n = len(line)
    while i < n:
        two = line[i:i + 2]
        if block:
            if two == "-/":
                block = False
                i += 2
            else:
                i += 1
            continue
        if in_string:
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == '"':
                in_string = False
            i += 1
            continue
        if two == "--":
            break
        if two == "/-":
            block = True
            i += 2
            continue
        if line[i] == '"':
            in_string = True
            i += 1
            continue
        out.append(line[i])
        i += 1
    return "".join(out), block, in_string


def statement(lines: list[str], start: int, end: int, block_decl: bool) -> str:
    """The statement text of one declaration, normalized."""
    kept: list[str] = []
    depth = 0
    block = False
    in_string = False
    for line in lines[start:end]:
        code, block, in_string = code_only(line, block, in_string)
        kept.append(code)
        if block_decl:
            continue
        j = 0
        while j < len(code):
            c = code[j]
            if c in OPEN:
                depth += 1
            elif c in CLOSE:
                depth = max(0, depth - 1)
            elif c == ":" and depth == 0 and code[j:j + 2] == ":=":
                kept[-1] = code[:j]
                return normalize(kept)
            j += 1
        if re.match(r"^\s*where\b", code):
            kept[-1] = ""
            return normalize(kept)
    return normalize(kept)


def normalize(lines: list[str]) -> str:
    return " ".join(" ".join(lines).split())


def package_statements(pkg: Path) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for path in sorted(pkg.rglob("*.lean")):
        parts = path.relative_to(pkg).parts
        if any(p.startswith(".") or p in SKIP_DIRS for p in parts):
            continue
        lines = path.read_text(errors="replace").splitlines()
        codes: list[str] = []
        block = in_string = False
        for line in lines:
            code, block, in_string = code_only(line, block, in_string)
            codes.append(code)
        starts = [(i, m.group("kind"), m.group("name"))
                  for i, l in enumerate(codes) if (m := DECL_RE.match(l))]
        if not starts:
            continue
        module = ".".join(path.relative_to(pkg).with_suffix("").parts)
        decls: dict[str, str] = {}
        for k, (i, kind, name) in enumerate(starts):
            end = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
            text = statement(lines, i, end, bool(BLOCK_RE.match(kind)))
            decls[name] = hashlib.sha256(text.encode()).hexdigest()[:16]
        out[module] = decls
    return out


def load_manifest(path: Path) -> dict:
    raw = json.loads(path.read_text())
    if raw.get("fmt") != "estate.data" or raw.get("kind") != KIND:
        raise SystemExit(f"lean-statement-hash: {path} is not a {KIND} manifest")
    return raw["data"]["statements"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Lean statement drift gate")
    ap.add_argument("--pkg", default=".", help="Lean package directory")
    ap.add_argument("--manifest", help="write the manifest here")
    ap.add_argument("--check", metavar="FILE", help="compare against this manifest")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    pkg = Path(args.pkg).resolve()
    if not pkg.is_dir():
        print(f"lean-statement-hash: not a directory: {pkg}", file=sys.stderr)
        return 2
    statements = package_statements(pkg)

    if args.manifest:
        doc = {"fmt": "estate.data", "ver": 1, "kind": KIND,
               "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "data": {"package": pkg.name, "statements": statements}}
        Path(args.manifest).write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
        print(f"lean-statement-hash: wrote {args.manifest} "
              f"({sum(len(v) for v in statements.values())} declarations)")

    if args.check:
        base = load_manifest(Path(args.check))
        drift = []
        for module in sorted(set(base) | set(statements)):
            old, new = base.get(module, {}), statements.get(module, {})
            for name in sorted(set(old) | set(new)):
                if old.get(name) != new.get(name):
                    state = "added" if name not in old else \
                        "removed" if name not in new else "changed"
                    drift.append({"module": module, "decl": name, "state": state})
        if args.json:
            print(json.dumps({"drift": drift}, indent=2))
        else:
            for row in drift:
                print(f"  ✗ {row['state']}: {row['module']}::{row['decl']}")
            print(f"lean-statement-hash: {len(drift)} statement drift(s)"
                  if drift else "lean-statement-hash: statements match the manifest")
        if drift:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
