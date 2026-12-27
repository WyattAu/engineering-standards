#!/usr/bin/env python3
"""gen-llms: emit llms.txt from a repo's truth table (SPEC-CORE SC-10).

Format (SPEC-CORE §10): title, one-paragraph summary, bulleted links; every
truth-table path appears as a link target. Regeneration is part of any
spec-file change; running this after a canon edit satisfies the freshness
check in spec-audit.py.

Usage:
    gen-llms.py [REPO_DIR]     # default: cwd; writes REPO/llms.txt
Exit codes: 0 written, 1 no contract/truth table found, 2 usage error.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

TT = "## Where the truth lives"


def truth_paths(text: str) -> list[str]:
    rows, in_section = [], False
    for line in text.splitlines():
        if line.strip() == TT:
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if in_section and line.strip().startswith("|"):
            rows += [m.strip("` ") for m in re.findall(r"`[^`]+`", line)]
    return sorted(set(rows))


def summary(text: str) -> str:
    """First non-heading, non-table paragraph of the contract file."""
    para: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if para:
                break
            continue
        if s.startswith(("#", "|", ">", "```")):
            if para:
                break
            continue
        para.append(s)
    return " ".join(para)[:400]


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    if len(sys.argv) > 2:
        print("usage: gen-llms.py [REPO_DIR]", file=sys.stderr)
        return 2
    contract = None
    for name in ("AGENTS.md", "README.md"):
        p = root / name
        if p.is_file():
            contract = p
            break
    if contract is None:
        print(f"gen-llms: no AGENTS.md or README.md in {root}", file=sys.stderr)
        return 1
    text = contract.read_text(encoding="utf-8", errors="replace")
    paths = truth_paths(text)
    if not paths:
        print(f"gen-llms: {contract.name}: truth table has no path rows", file=sys.stderr)
        return 1
    title = root.name
    lines = [f"# {title}", "", f"> {summary(text) or f'{title}: estate repo.'}", ""]
    for p in paths:
        label = p.rstrip("/").split("/")[-1] or p
        lines.append(f"- [{label}]({p})")
    lines.append("")
    out = root / "llms.txt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"gen-llms: wrote {out} ({len(paths)} links)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
