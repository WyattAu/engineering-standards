#!/usr/bin/env python3
"""check-crate-duplication: per-repo duplicate crate budget.

Reads Cargo.lock files offline (no cargo needed). For each repo, counts
dependency names present at more than one version; a repo over budget is a
finding. Also prints the estate-wide worst offenders as context.

Usage: check-crate-duplication.py [--root DIR] [--budget N] [--json]
Exit: 0 no repo over budget, 1 at least one over, 2 usage error.
"""
from __future__ import annotations
import argparse, json, pathlib, sys
from collections import Counter, defaultdict

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None


def repo_dups(lock: pathlib.Path) -> dict[str, list[str]]:
    data = tomllib.loads(lock.read_text(errors="replace"))
    versions: dict[str, set[str]] = defaultdict(set)
    for pkg in data.get("package", []):
        if pkg.get("source"):  # registry crates only
            versions[pkg["name"]].add(pkg["version"])
    return {n: sorted(v) for n, v in versions.items() if len(v) > 1}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=pathlib.Path,
                    default=pathlib.Path.home() / "dev/src/github.com/WyattAu")
    ap.add_argument("--budget", type=int, default=10,
                    help="max duplicated crates in one repo")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if tomllib is None:
        print("check-crate-duplication: needs Python 3.11+ (tomllib)", file=sys.stderr)
        return 2
    per_repo: dict[str, int] = {}
    offender_repos: Counter = Counter()
    for lock in args.root.glob("*/Cargo.lock"):
        try:
            dups = repo_dups(lock)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        per_repo[lock.parent.name] = len(dups)
        offender_repos.update(dups.keys())  # one count per repo, not per version
    over = {r: n for r, n in per_repo.items() if n > args.budget}
    if args.json:
        print(json.dumps({"over_budget": over,
                          "worst_crates": offender_repos.most_common(15)}, indent=1))
    else:
        for repo, n in sorted(over.items(), key=lambda kv: -kv[1])[:12]:
            print(f"{n:3d} dup  {repo}")
        print("\nworst crates (repos affected):")
        for crate, n in offender_repos.most_common(6):
            print(f"  {crate}: {n}")
        print(f"\n{len(per_repo)} lockfiles, {len(over)} repos over budget {args.budget}")
    return 1 if over else 0


if __name__ == "__main__":
    raise SystemExit(main())
