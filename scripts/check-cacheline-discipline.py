#!/usr/bin/env python3
"""check-cacheline-discipline: advisory static scan for cacheline red flags.

CL-3, CL-4, and CL-7 in docs/CACHELINE-STANDARD.md say padding is the
dedicated CachePadded<T> type, independently written atomics never share a
cache line, and an alignment override carries a comment. The patterns that
are cheap to see statically:

  CL-A  two adjacent atomic fields in one struct with no padding field
        between them (heuristic: both types contain "Atomic", neither is
        wrapped in CachePadded/Padded, neither field name is a pad)
  CL-B  #[repr(align(N))] with N != 64 and no comment explaining the
        override (64 is the documented estate cacheline)
  CL-C  an ad-hoc `[u8; 64]` padding field (use CachePadded<T>)

Advisory: it reports, it does not block. Runtime false sharing needs
perf c2c (ADR-0028); this is the deterministic half.

Usage:
    check-cacheline-discipline.py [paths ...]   # files or directories
    check-cacheline-discipline.py --root DIR     # whole tree

Exit codes: 0 clean, 1 findings, 2 usage error.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

SKIP_DIRS = {"target", "node_modules", ".git", "vendor", "dist", "build", "reports", ".cache"}

ALIGN_RE = re.compile(r"repr\(\s*align\(\s*(\d+)\s*\)\s*\)")
U8_PAD_RE = re.compile(r"\[\s*u8\s*;\s*64\s*\]")
STRUCT_RE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?struct\s+([A-Za-z_][A-Za-z0-9_]*)\b")
FIELD_RE = re.compile(
    r"^\s*(?:pub(?:\([^)]*\))?\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.+?)\s*,?\s*$"
)


def strip_comment(line: str) -> str:
    """Drop a trailing // comment. Naive around string literals, which is fine
    for field and attribute lines and keeps the scan dependency-free."""
    index = line.find("//")
    return line[:index] if index >= 0 else line


def is_atomic(field_type: str) -> bool:
    return "Atomic" in field_type


def is_padded(field_name: str, field_type: str) -> bool:
    """A field that isolates whatever follows: a padding wrapper by type, or
    a conventional pad field by name."""
    return (
        "CachePadded" in field_type
        or "Padded" in field_type
        or "Padding" in field_type
        or "pad" in field_name.lower()
    )


def check_fields(path: pathlib.Path, struct_name: str, fields: list[tuple[int, str, str]]) -> list[str]:
    findings: list[str] = []
    previous: tuple[str, str, int] | None = None
    for number, name, field_type in fields:
        if is_padded(name, field_type):
            previous = None
            continue
        if not is_atomic(field_type):
            previous = None
            continue
        if previous is not None:
            findings.append(
                f"{path}:{number}: CL-A adjacent atomic fields "
                f"`{previous[0]}` ({previous[1]}) and `{name}` ({field_type}) "
                f"in `{struct_name}` with no padding between; wrap each in CachePadded<T>"
            )
        previous = (name, field_type, number)
    return findings


def scan_structs(path: pathlib.Path, lines: list[str]) -> list[str]:
    findings: list[str] = []
    current: dict | None = None
    pending: tuple[str, int] | None = None
    depth = 0
    for number, raw in enumerate(lines, start=1):
        line = strip_comment(raw)
        if current is None:
            if pending is not None:
                if "{" in line:
                    current = {"name": pending[0], "fields": []}
                    depth = line.count("{") - line.count("}")
                    pending = None
                    if depth <= 0:
                        findings.extend(check_fields(path, current["name"], current["fields"]))
                        current = None
                elif ";" in line or STRUCT_RE.match(line):
                    pending = None
                continue
            match = STRUCT_RE.match(line)
            if not match:
                continue
            if "{" in line:
                current = {"name": match.group(1), "fields": []}
                depth = line.count("{") - line.count("}")
                if depth <= 0:
                    findings.extend(check_fields(path, current["name"], current["fields"]))
                    current = None
            else:
                pending = (match.group(1), number)
            continue
        depth += line.count("{") - line.count("}")
        if depth <= 0:
            findings.extend(check_fields(path, current["name"], current["fields"]))
            current = None
            continue
        if depth == 1:
            match = FIELD_RE.match(line)
            if match:
                current["fields"].append((number, match.group(1), match.group(2).strip()))
    return findings


def attribute_start(lines: list[str], number: int) -> int:
    """First line (1-based) of the attribute containing `number`, walking up
    through a multiline #[cfg_attr(...)] or #[repr(...)] block."""
    start = number
    while start > 1:
        previous = lines[start - 2].strip()
        if (
            previous.startswith("#[")
            or previous.startswith("#![")
            or previous.endswith("(")
            or previous.endswith(",")
        ):
            start -= 1
            continue
        break
    return start


def scan_align(path: pathlib.Path, lines: list[str]) -> list[str]:
    findings: list[str] = []
    comment_above = [False] * (len(lines) + 1)
    run = False
    for number, raw in enumerate(lines, start=1):
        comment_above[number] = run
        run = raw.strip().startswith("//")
    for number, raw in enumerate(lines, start=1):
        for match in ALIGN_RE.finditer(raw):
            size = int(match.group(1))
            if size == 64:
                continue
            if comment_above[attribute_start(lines, number)]:
                continue
            findings.append(
                f"{path}:{number}: CL-B #[repr(align({size}))]; 64 is the documented "
                f"estate cacheline, and a target-specific override needs a comment "
                f"naming the target and the source"
            )
    return findings


def scan_u8_pad(path: pathlib.Path, lines: list[str]) -> list[str]:
    findings: list[str] = []
    for number, raw in enumerate(lines, start=1):
        if U8_PAD_RE.search(strip_comment(raw)):
            findings.append(
                f"{path}:{number}: CL-C ad-hoc `[u8; 64]` padding field; "
                f"use CachePadded<T> from the L0 kit"
            )
    return findings


def check_file(path: pathlib.Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as error:
        return [f"{path}: unreadable ({error})"]
    lines = text.splitlines()
    return scan_structs(path, lines) + scan_align(path, lines) + scan_u8_pad(path, lines)


def files_from(roots: list[pathlib.Path]) -> list[pathlib.Path]:
    seen: set[pathlib.Path] = set()
    for root in roots:
        if root.is_file() and root.suffix == ".rs":
            seen.add(root)
        elif root.is_dir():
            for p in root.rglob("*.rs"):
                if p.is_file() and not any(part in SKIP_DIRS for part in p.parts):
                    seen.add(p)
    return sorted(seen)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=pathlib.Path,
                        help="files or directories to check (default: current tree)")
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path("."),
                        help="tree root when no paths are given")
    args = parser.parse_args(argv)

    roots = args.paths or [args.root]
    files = files_from(roots)
    if not files:
        print("check-cacheline-discipline: no Rust sources found", file=sys.stderr)
        return 0

    findings: list[str] = []
    for path in files:
        findings.extend(check_file(path))

    if findings:
        counts = {rule: sum(f" {rule} " in f for f in findings) for rule in ("CL-A", "CL-B", "CL-C")}
        print(
            "check-cacheline-discipline: %d finding(s) in %d file(s) "
            "(advisory: CL-A %d, CL-B %d, CL-C %d)\n"
            % (len(findings), len(files), counts["CL-A"], counts["CL-B"], counts["CL-C"])
        )
        for finding in findings:
            print(f"  {finding}")
        print("\nSee docs/CACHELINE-STANDARD.md (CL-3, CL-4, CL-7).")
        return 1

    print(f"check-cacheline-discipline: clean ({len(files)} Rust file(s) checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
