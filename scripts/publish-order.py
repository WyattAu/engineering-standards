#!/usr/bin/env python3
"""Publish-order generator: topologically sorts a Cargo workspace's
members by their intra-workspace dependencies (dependencies publish
first). Replaces hand-ordering at release time (pipe-kit 0.1.1:
handoff -> async -> mpmc was ordered by hand).

Usage:
    publish-order.py [workspace-dir]     # default: current directory

Prints one package name per line. Errors on cycles (a cyclic workspace
cannot be published incrementally).
"""
import glob
import os
import re
import sys


def parse_members(root):
    toml = open(os.path.join(root, "Cargo.toml")).read()
    block = re.search(r"members\s*=\s*\[(.*?)\]", toml, re.S)
    entries = re.findall(r'"([^"]+)"', block.group(1)) if block else []
    members = []
    for e in entries:
        if "*" in e:
            members += [os.path.relpath(p, root)
                        for p in glob.glob(os.path.join(root, e))
                        if os.path.isfile(os.path.join(p, "Cargo.toml"))]
        elif os.path.isfile(os.path.join(root, e, "Cargo.toml")):
            members.append(e)
    return members


def parse_pkg(root, rel):
    toml = open(os.path.join(root, rel, "Cargo.toml")).read()
    name = re.search(r'^name\s*=\s*"([^"]+)"', toml, re.M).group(1)
    deps = set()
    section = None
    for line in toml.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1]
        elif section and ("dependencies" in section or "dependencies" == section.split(".")[-1]):
            m = re.match(r'([A-Za-z0-9_-]+)\s*=', s)
            if m:
                deps.add(m.group(1))
    return name, deps


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    members = parse_members(root)
    pkgs = {}
    for rel in members:
        name, deps = parse_pkg(root, rel)
        pkgs[name] = deps
    order, seen = [], {}

    def visit(n, stack):
        if seen.get(n) == 2:
            return
        if seen.get(n) == 1:
            raise SystemExit("cycle: " + " -> ".join(stack + [n]))
        seen[n] = 1
        for d in sorted(pkgs.get(n, ())):
            if d in pkgs:
                visit(d, stack + [n])
        seen[n] = 2
        order.append(n)

    for n in sorted(pkgs):
        visit(n, [])
    print("\n".join(order))


if __name__ == "__main__":
    main()
