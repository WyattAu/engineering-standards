#!/usr/bin/env python3
"""lean-import-graph: import DAG metrics for a Lean package.

One module is one re-elaboration unit: editing a module rebuilds it and
every module that transitively imports it. This tool makes that cascade
visible and computable:

  - fan-in and cascade size (transitive importers) per module
  - the affected set for a change list (changed modules + their cascade)
  - modules over a line budget (elaboration cost)
  - import cycles (a Lean package must not have one)

The graph is parsed statically from `import` lines. No Lean toolchain is
needed, so it runs anywhere, including hosts where Lean is not allowed.

Usage:
    lean-import-graph.py [--pkg DIR] [--json] [--top N]
                         [--changed FILE_OR_MODULE ...] [--max-lines N]
                         [--cascade-budget N]
Exit codes: 0 clean, 1 findings (cycle, line budget, cascade budget), 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_.'!]+)")
SKIP_DIRS = {".lake", ".git", "build", "target"}


def discover(pkg: Path) -> tuple[Path, list[Path]]:
    """Return (src_dir, lean_files) for a package, honouring lakefile srcDir."""
    src = pkg
    lf = pkg / "lakefile.toml"
    if lf.is_file():
        m = re.search(r'^srcDir\s*=\s*"([^"]+)"', lf.read_text(errors="replace"), re.M)
        if m:
            src = pkg / m.group(1)
    files = []
    if src.is_dir():
        for p in sorted(src.rglob("*.lean")):
            parts = p.relative_to(pkg).parts
            if not any(part.startswith(".") or part in SKIP_DIRS for part in parts):
                files.append(p)
    return src, files


def module_name(src: Path, path: Path) -> str:
    rel = path.relative_to(src).with_suffix("")
    return ".".join(rel.parts)


def build_graph(src: Path, files: list[Path]) -> dict:
    modules = {module_name(src, f): f for f in files}
    imports: dict[str, list[str]] = {}
    external: dict[str, list[str]] = {}
    for name, path in modules.items():
        internal, ext = [], []
        for line in path.read_text(errors="replace").splitlines():
            m = IMPORT_RE.match(line)
            if not m:
                continue
            target = m.group(1)
            (internal if target in modules else ext).append(target)
        imports[name] = internal
        external[name] = ext
    importers: dict[str, list[str]] = defaultdict(list)
    for name, targets in imports.items():
        for t in targets:
            importers[t].append(name)
    return {"modules": modules, "imports": imports, "importers": dict(importers),
            "external": external}


def cascade(graph: dict, start: str) -> set[str]:
    """Every module that transitively imports `start` (excludes start)."""
    seen: set[str] = set()
    todo = deque(graph["importers"].get(start, []))
    while todo:
        m = todo.popleft()
        if m in seen or m == start:
            continue
        seen.add(m)
        todo.extend(graph["importers"].get(m, []))
    return seen


def cycles(graph: dict) -> list[list[str]]:
    """Strongly connected components with more than one node (Tarjan-lite)."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    out: list[list[str]] = []
    counter = [0]

    def visit(v: str) -> None:
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in graph["imports"].get(v, []):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))

    for v in graph["imports"]:
        if v not in index:
            visit(v)
    return out


def is_proof(module: str) -> bool:
    parts = module.split(".")
    return any(p.lower() == "proofs" for p in parts[:-1]) or \
        parts[-1].lower().startswith("proof_")


def line_count(path: Path) -> int:
    return sum(1 for _ in path.open("rb"))


def normalize_changed(graph: dict, items: list[str]) -> list[str]:
    modules = graph["modules"]
    out = []
    for item in items:
        if item in modules:
            out.append(item)
            continue
        p = Path(item)
        for name, path in modules.items():
            if path == p or path.as_posix().endswith(item):
                out.append(name)
                break
        else:
            out.append(item)  # report it as unknown rather than drop it
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Lean import DAG metrics")
    ap.add_argument("--pkg", default=".", help="Lean package directory")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--top", type=int, default=10, help="hubs to print")
    ap.add_argument("--changed", nargs="+", default=[], metavar="FILE_OR_MODULE")
    ap.add_argument("--max-lines", type=int, default=0,
                    help="report modules above this line count (0 disables)")
    ap.add_argument("--cascade-budget", type=int, default=0,
                    help="report modules whose change rebuilds more than N modules (0 disables)")
    args = ap.parse_args()

    pkg = Path(args.pkg).resolve()
    if not pkg.is_dir():
        print(f"lean-import-graph: not a directory: {pkg}", file=sys.stderr)
        return 2
    src, files = discover(pkg)
    if not files:
        print(f"lean-import-graph: no Lean files under {src}", file=sys.stderr)
        return 2

    graph = build_graph(src, files)
    modules = graph["modules"]
    internal_edges = sum(len(v) for v in graph["imports"].values())
    ext_names = sorted({t for v in graph["external"].values() for t in v})
    cyc = cycles(graph)
    cascades = {m: len(cascade(graph, m)) for m in modules}
    fan_in = {m: len(graph["importers"].get(m, [])) for m in modules}
    lines = {m: line_count(p) for m, p in modules.items()}
    over = {m: n for m, n in lines.items() if args.max_lines and n > args.max_lines}
    over_cascade = {m: c for m, c in cascades.items()
                    if args.cascade_budget and c > args.cascade_budget}
    affected: list[str] = []
    unknown: list[str] = []
    if args.changed:
        changed = normalize_changed(graph, args.changed)
        unknown = [c for c in changed if c not in modules]
        hit: set[str] = {c for c in changed if c in modules}
        for c in list(hit):
            hit |= cascade(graph, c)
        affected = sorted(hit)

    result = {
        "package": pkg.name,
        "modules": len(modules),
        "internal_edges": internal_edges,
        "external_imports": len(ext_names),
        "external_names": ext_names[:20],
        "cycles": cyc,
        "top_cascade": [
            {"module": m, "cascade": cascades[m], "fan_in": fan_in[m],
             "lines": lines[m], "proof": is_proof(m)}
            for m in sorted(cascades, key=lambda m: (-cascades[m], -fan_in[m], m))[:args.top]
        ],
        "over_budget": over,
        "cascade_over_budget": over_cascade,
        "affected": affected,
        "unknown_changed": unknown,
    }

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"package {pkg.name}: {len(modules)} modules, "
              f"{internal_edges} internal edges, {len(ext_names)} external imports")
        if cyc:
            for comp in cyc:
                print(f"  ✗ cycle: {' -> '.join(comp)}")
        if over:
            print(f"  ✗ {len(over)} modules over {args.max_lines} lines "
                  f"(worst {max(over, key=over.get)} {over[max(over, key=over.get)]})")
        if over_cascade:
            print(f"  ✗ {len(over_cascade)} modules cascade over {args.cascade_budget} "
                  f"(worst {max(over_cascade, key=over_cascade.get)} "
                  f"{over_cascade[max(over_cascade, key=over_cascade.get)]})")
        print(f"  top {min(args.top, len(cascades))} rebuild hubs (cascade = modules rebuilt):")
        for row in result["top_cascade"]:
            tag = " proof" if row["proof"] else ""
            print(f"    {row['module']:<50} cascade {row['cascade']:>4}  "
                  f"fan-in {row['fan_in']:>3}  {row['lines']:>5} lines{tag}")
        if args.changed:
            if unknown:
                print(f"  ! unknown change targets: {', '.join(unknown)}")
            print(f"  affected set: {len(affected)} modules "
                  f"(of {len(modules)}) build for this change")
    if cyc or over or over_cascade:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
