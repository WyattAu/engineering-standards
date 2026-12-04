#!/usr/bin/env python3
"""Estate redundancy sweep (roadmap M-14): find byte-identical files
across repos and fail on NEW duplicates vs a recorded baseline.

Run locally on the workstation (this needs the estate clones):

    python3 scripts/redundancy-sweep.py \\
        --root ~/dev/src/github.com/WyattAu \\
        --baseline ~/.local/share/estate/redundancy-baseline.json

First run records the baseline (everything found is "known"). Later runs
fail on duplicates NOT in the baseline -- new copy-paste is caught at the
moment it appears, matching the A0 survey's findings (clawdius x3,
fresco x2 byte-identical billing/RNG files). `--update-baseline` re-records
after a deliberate dedup/absorption (e.g. migrating onto algo-kit crates).

Excluded: .git, target dirs, lockfiles (matched by exact name), glob
patterns like `*.bak` (fnmatch against the file name), vendored trees,
generated dirs, and runtime artifact dirs (.lake, .hypothesis,
.fleet-worktrees).

Clone-aware grouping (2026-12-04): each repo resolves a canonical
identity from its git origin (`git config remote.origin.url`, last path
component, `.git` stripped). A repo whose origin resolves to another
swept repo's name shares that repo's identity, so scratch clones
(fresco-xbuild) and driver clones (clawdius-driver) collapse into their
canonical repo. Files are keyed by (identity, relative path, hash): a
hash forms a duplicate group only when identical bytes still appear at
2+ distinct identity+path entries, i.e. cross-repo copy-paste or
intra-repo duplication. Pure clone-vs-origin pairs never form groups,
and group paths are reported under the canonical repo's name.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import sys

import datafmt
from collections import defaultdict
from pathlib import Path

EXCLUDED_DIRS = {".git", "target", "node_modules", "vendor", "dist", ".turbo", "__pycache__", ".venv", "venv",
                 ".fleet-worktrees", ".lake", ".hypothesis"}
EXCLUDED_NAMES = {"Cargo.lock", "package-lock.json", "pnpm-lock.yaml", "uv.lock", "flake.lock", "*.bak"}
MAX_BYTES = 5 * 1024 * 1024  # skip absurd files; duplicates there are not code


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _origin_url(repo: Path) -> str | None:
    """Read remote.origin.url from a repo's git config; None when absent.

    Linked worktrees carry `.git` as a pointer file to the worktree
    gitdir; the shared remote config lives in the main repo's `.git`.
    """
    dot_git = repo / ".git"
    candidates: list[Path] = []
    if dot_git.is_dir():
        candidates.append(dot_git / "config")
    elif dot_git.is_file():
        try:
            line = dot_git.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return None
        if line.startswith("gitdir:"):
            gitdir = Path(line.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = repo / gitdir
            main = Path(gitdir.as_posix().split("/worktrees/", 1)[0])
            candidates.extend((main / "config", gitdir / "config"))
    for cfg in candidates:
        try:
            text = cfg.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        section = None
        for raw in text.splitlines():
            line = raw.strip()
            if line.startswith("["):
                section = line.strip("[]").strip()
            elif section == 'remote "origin"' and line.startswith("url"):
                return line.split("=", 1)[1].strip()
    return None


def _origin_repo_name(url: str) -> str:
    """Last path component of an origin URL, `.git` stripped: scp-style
    (git@host:owner/name.git), https URLs, and plain local paths all
    normalize to the bare repo name."""
    tail = url.rstrip("/").replace(":", "/").split("/")[-1]
    return tail[:-4] if tail.endswith(".git") else tail


def repo_identity(repo: Path, names: set[str]) -> str:
    """Canonical identity of a repo for clone-aware grouping: the origin's
    repo name when it matches another repo in the swept tree (clone of an
    estate repo), else the repo's own name (independent or foreign origin)."""
    url = _origin_url(repo)
    if url is None:
        return repo.name
    origin = _origin_repo_name(url)
    return origin if origin in names else repo.name


def iter_repo_files(root: Path) -> dict[str, list[str]]:
    """Map content-hash -> [canonical relative paths] for a tree of repos.

    Clone-aware: entries are (identity, relative path) pairs, so a clone
    contributes no second entry for bytes its canonical repo already
    carries; a hash is reported only when 2+ entries survive.
    """
    repos = sorted(p for p in root.iterdir() if p.is_dir() and (p / ".git").exists())
    names = {r.name for r in repos}
    identities = {r.name: repo_identity(r, names) for r in repos}
    by_hash: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for repo in repos:
        identity = identities[repo.name]
        for path in repo.rglob("*"):
            if not path.is_file():
                continue
            if any(part in EXCLUDED_DIRS for part in path.parts):
                continue
            if any(fnmatch.fnmatchcase(path.name, pat) for pat in EXCLUDED_NAMES):
                continue
            try:
                if path.stat().st_size > MAX_BYTES or path.stat().st_size == 0:
                    continue
                digest = sha256(path)
            except OSError:
                continue
            by_hash[digest].add((identity, path.relative_to(repo).as_posix()))
    return {h: sorted(f"{i}/{p}" for i, p in entries)
            for h, entries in by_hash.items() if len(entries) > 1}


BASELINE_KIND = "engineering-standards.redundancy-baseline"


def load_baseline(path: Path) -> set[str]:
    if not path.exists():
        return set()
    # estate.data v1 (AGENTS.md mandate): envelope-wrapped, kind-validated;
    # a legacy bare-payload baseline loads as-is and re-wraps on the next
    # --update-baseline. Corrupt files start empty but LOUD.
    data = datafmt.load(str(path), BASELINE_KIND, default={})
    if not isinstance(data, dict):
        print(f"LOUD: {path}: baseline payload is not an object; ignoring", file=sys.stderr)
        return set()
    return set(data)


def record_baseline(path: Path, groups: dict[str, list[str]]) -> None:
    datafmt.save(str(path), BASELINE_KIND, dict(sorted(groups.items())))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, help="estate repo tree root")
    parser.add_argument("--baseline", required=True, help="baseline JSON path")
    parser.add_argument("--update-baseline", action="store_true",
                        help="record current duplicates as known, exit 0")
    parser.add_argument("--report", action="store_true",
                        help="print every duplicate group, known or new")
    args = parser.parse_args()

    root = Path(args.root).expanduser()
    baseline_path = Path(args.baseline).expanduser()
    baseline_path.parent.mkdir(parents=True, exist_ok=True)

    groups = iter_repo_files(root)
    baseline = load_baseline(baseline_path)

    if args.update_baseline:
        record_baseline(baseline_path, groups)
        print(f"baseline recorded: {len(groups)} duplicate groups -> {baseline_path}")
        return 0

    new_groups = {h: ps for h, ps in groups.items() if h not in baseline}
    print(f"redundancy sweep: {len(groups)} duplicate groups, {len(new_groups)} NEW")

    if args.report:
        for h, ps in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            marker = "NEW " if h in new_groups else "know"
            print(f"[{marker}] {len(ps)} identical files:")
            for p in ps:
                print(f"    {p}")

    if new_groups:
        for h, ps in sorted(new_groups.items(), key=lambda kv: -len(kv[1])):
            print(f"NEW duplicate group ({len(ps)} files):")
            for p in ps:
                print(f"    {p}")
        print("fix by absorbing into a kit crate (CONSUMERS registration), "
              "or re-record with --update-baseline after a deliberate dedup")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
