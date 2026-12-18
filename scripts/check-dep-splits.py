#!/usr/bin/env python3
"""DS oracle: dependency families must have at most one requested major.

Scans every estate Cargo.toml for direct dependency pins and reports
families where more than one major (or 0.x minor) is requested across
the estate tree. Gate-ready: exit 1 when splits exist, 0 when clean.

Writes an estate.data v1 envelope to ~/.local/state/dep-splits.json.
"""
import collections
import datetime
import json
import pathlib
import re
import sys

ESTATE = pathlib.Path.home() / "dev/src/github.com/WyattAu"
STATE = pathlib.Path.home() / ".local/state/dep-splits.json"
EXCLUDE_DIRS = {"target", "node_modules", "vendor", ".git", ".lake", "testdata", ".specs",
                "submissions"}
# codebase-copy checkouts: same codebase as their upstream, excluded from
# family counts (they inherit the fix when the PR merges)
EXCLUDE_REPOS = {"Tachyon-lru-pr", "tachyon-head-wt"}
# vendored upstream forks import their own dependency universe; estate
# policy (DS-2) does not govern their pins
FORK_REPOS = {"cargo-semver-checks", "continuwuity"}
SECTION_RE = re.compile(r"^\[(?:dev-|build-)?dependencies\]")
DEP_RE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_-]*)\s*=\s*(.+)$")
VER_RE = re.compile(r'[\'"](\d+)\.(\d+)(?:\.\d+)?')

dep_re = DEP_RE
# dep name -> family key -> [(relpath, lineno, requested)]
families: dict = collections.defaultdict(lambda: collections.defaultdict(list))
manifests = 0

for manifest in sorted(ESTATE.rglob("Cargo.toml")):
    parts = set(manifest.relative_to(ESTATE).parts)
    if parts & EXCLUDE_DIRS:
        continue
    if manifest.relative_to(ESTATE).parts[0] in EXCLUDE_REPOS | FORK_REPOS:
        continue
    if "workspace-hack" in manifest.parts:
        continue  # hakari-generated; governed by DS-4, not DS-2
    try:
        lines = manifest.read_text(errors="replace").splitlines()
    except OSError:
        continue
    manifests += 1
    in_deps = False
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("["):
            in_deps = bool(SECTION_RE.match(stripped))
            continue
        if not in_deps or "=" not in stripped or stripped.startswith("#"):
            continue
        m = dep_re.match(stripped)
        if not m:
            continue
        value = m.group(2)
        if re.search(r"\b(workspace|path|git)\s*=", value):
            continue
        v = VER_RE.search(value)
        if not v:
            continue
        major, minor = int(v.group(1)), int(v.group(2))
        key = f"{m.group(1)}@{major}" + (f".{minor}" if major == 0 else "")
        rel = str(manifest.relative_to(ESTATE))
        families[m.group(1)][key].append((rel, lineno, v.group(0).strip("'\"")))

splits = {
    name: {k: v for k, v in keys.items()}
    for name, keys in families.items()
    if len(keys) > 1
}

out = []
for name in sorted(splits):
    keys = splits[name]
    total = sum(len(v) for v in keys.values())
    spread = ", ".join(f"{k} ×{len(v)}" for k, v in sorted(keys.items()))
    out.append(f"{name}: {spread} ({total} manifests)")
    for rel, lineno, ver in sorted(v for vals in keys.values() for v in vals)[:3]:
        out.append(f"  e.g. {rel}:{lineno} \"{ver}\"")

summary_lines = len(out)
print("\n".join(out[:40]))
if summary_lines > 40:
    print(f"... {summary_lines - 40} more lines")
print(f"\nscanned {manifests} manifests; {len(splits)} split families; "
      f"{sum(len(v) for v in splits.values())} distinct majors/minors across splits")

STATE.parent.mkdir(parents=True, exist_ok=True)
now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
envelope = {
    "fmt": "estate.data",
    "ver": 1,
    "kind": "engineering-standards.dep-splits",
    "updated_at": now,
    "data": {
        "scanned_manifests": manifests,
        "split_families": len(splits),
        "splits": {
            name: {k: [{"file": f, "line": n, "requested": s} for f, n, s in v]
                   for k, v in keys.items()}
            for name, keys in splits.items()
        },
    },
}
STATE.write_text(json.dumps(envelope, indent=1, sort_keys=True))
sys.exit(1 if splits else 0)
