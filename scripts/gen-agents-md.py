#!/usr/bin/env python3
"""gen-agents-md: project AGENTS.md stubs from the estate registry.

Per the 2026-12-09 decision: generated projections with hand-authored
refinements. Three modes:

  --scan              report coverage across the dev tree (default)
  --write <repo>      adopt into ONE repo (creates or updates a
                      generated AGENTS.md; commits nothing)
  --stage             write every missing projection into
                      agents-projections/ (one commit-able tree)

Rules:
  - A hand-written AGENTS.md (no generated marker) is NEVER touched.
  - A generated AGENTS.md has managed regions replaced on regen;
    everything outside them (hand refinements) is preserved verbatim.
  - The projection carries only registry truth + canon pointers; the
    valuable content (hard rules, traps, dogfood ledger) starts as
    placeholders for the session that works on the repo.
"""
import argparse
import datetime as dt
import pathlib
import sys

import yaml

HOME = pathlib.Path.home()
ES_ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ES_ROOT / "estate.yml"
DEV_TREE = HOME / "dev/src/github.com/WyattAu"
STAGE = ES_ROOT / "agents-projections"
GEN_BEGIN = "<!-- gen-agents-md v1 managed: begin (regenerate with scripts/gen-agents-md.py) -->"
GEN_END = "<!-- gen-agents-md v1 managed: end -->"
HAND_BEGIN = "<!-- hand-authored: preserved on regeneration -->"
HAND_END = "<!-- end hand-authored -->"


def render(name: str, entry: dict) -> str:
    area = entry.get("area", "?")
    status = entry.get("status", "?")
    notes = (entry.get("notes") or "").strip()
    crates = entry.get("crates") or []
    site = (entry.get("site") or {}).get("url")
    docs = entry.get("docs") or {}
    tier = docs.get("tier", "")
    crate_line = ", ".join(f"`{c}`" for c in crates) if crates else "none published"
    lines = [
        f"# AGENTS.md — {name}",
        "",
        GEN_BEGIN,
        f"Generated {dt.date.today().isoformat()} from engineering-standards/estate.yml.",
        "",
        f"**What this is**: {notes or 'see estate.yml'}",
        "",
        "| Registry | |",
        "|---|---|",
        f"| area | {area} |",
        f"| status | {status} |",
        f"| crates.io | {crate_line} |",
    ]
    if site:
        lines.append(f"| site | <{site}> |")
    if tier:
        lines.append(f"| docs tier | {tier} |")
    lines += [
        "",
        "**Canon**: validation ladder and invariants live in engineering-standards/",
        "AGENTS.md; fleet rules in ~/.config/opencode/instructions/; key pattern",
        "in the estate-keys skill. Dogfood before writing: `gh search code --owner WyattAu`.",
        GEN_END,
        "",
        HAND_BEGIN,
        "## Hard rules",
        "",
        "- (repo-specific rules; what would break if an agent ignored them?)",
        "",
        "## Known traps",
        "",
        "- (lessons that cost real debugging time)",
        HAND_END,
        "",
    ]
    return "\n".join(lines)


def apply_projection(target: pathlib.Path, rendered: str) -> str:
    """Write rendered content, preserving hand-authored regions if present."""
    if target.exists():
        existing = target.read_text()
        if GEN_BEGIN not in existing:
            return "skip-hand-written"
        # replace managed region, preserve everything outside
        pre = existing.split(GEN_BEGIN)[0]
        rest = existing.split(GEN_END, 1)[1] if GEN_END in existing else "\n"
        target.write_text(pre + GEN_BEGIN + "\n" +
                          rendered.split(GEN_BEGIN, 1)[1].split(GEN_END)[0].rstrip("\n") +
                          "\n" + GEN_END + rest)
        return "updated"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered)
    return "created"


def scan(repos_root: pathlib.Path):
    manifest = yaml.safe_load(MANIFEST.read_text())["repos"]
    hand = gen = missing = foreign = 0
    missing_list = []
    for repo in sorted(repos_root.glob("*/")):
        if not (repo / ".git").exists():
            continue
        name = repo.name
        agents = repo / "AGENTS.md"
        if not agents.exists():
            missing += 1
            in_registry = name in manifest
            missing_list.append(name + ("" if in_registry else " (not in registry)"))
            continue
        content = agents.read_text()
        if GEN_BEGIN in content:
            gen += 1
        else:
            hand += 1
    print(f"dev tree repos: hand-written AGENTS.md: {hand}, generated: {gen}, missing: {missing}")
    if missing_list:
        print("missing (first 20):")
        for m in missing_list[:20]:
            print("  -", m)
    return missing_list


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo", nargs="?", help="adopt into this repo (path or name under the dev tree)")
    ap.add_argument("--write", dest="write_repo", metavar="REPO", help="adopt into REPO (creates or updates generated AGENTS.md)")
    ap.add_argument("--scan", action="store_true", help="coverage report across the dev tree")
    ap.add_argument("--stage", action="store_true", help="write projections for all missing into agents-projections/")
    args = ap.parse_args()

    manifest = yaml.safe_load(MANIFEST.read_text())["repos"]

    if args.scan:
        scan(DEV_TREE)
        return 0

    if args.stage:
        STAGE.mkdir(exist_ok=True)
        made = skipped = 0
        for repo in sorted(DEV_TREE.glob("*/")):
            if not (repo / ".git").exists() or (repo / "AGENTS.md").exists():
                continue
            name = repo.name
            if name not in manifest:
                continue
            out = STAGE / name / "AGENTS.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render(name, manifest[name]))
            made += 1
        # never clobber hand-authored in staging
        for f in STAGE.glob("*/AGENTS.md"):
            if GEN_BEGIN not in f.read_text():
                f.unlink()
                skipped += 1
        print(f"staged {made} projections ({skipped} hand-authored protected)")
        return 0

    if args.write_repo or args.repo:
        target = args.write_repo or args.repo
        repo = pathlib.Path(target)
        if not repo.exists():
            repo = DEV_TREE / target
        name = repo.name
        if name not in manifest:
            print(f"{name}: not in the registry — projection needs a registry entry first", file=sys.stderr)
            return 2
        result = apply_projection(repo / "AGENTS.md", render(name, manifest[name]))
        print(f"{name}: {result}")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
