#!/usr/bin/env python3
"""Fail if one action is pinned to more than one SHA across the estate.

Loop 26: seven actions were pinned to two different SHAs in different repos
(checkout v4 and v7.0.1, setup-go v5 and v7.0.0, upload-artifact v7.0.1 and
v7.0.2, scorecard-action v2.4.1 and v2.4.4, ...). Every individual pin was
reproducible, so nothing looked wrong; the estate as a whole simply had no
single version of its own automation. 79 pins converged to one per action.

This gate reads the workflow files of every estate repo over the network and
fails on any action with more than one distinct SHA, so the split cannot come
back unnoticed.

Deliberately excluded: actions pinned to a moving branch (`master`, `stable`,
`release/v1` -- e.g. dtolnay/rust-toolchain for the MSRV gate), where two SHAs
mean two branches, not two versions.

Third invariant (Loop 26 re-run): splits are counted per action *repo*
(owner/repo), not per uses-path. `owner/repo/.github/workflows/kit.yml@sha`
keys separately from a direct `owner/repo@sha`, so two subpaths of one
action repo pinned to different commits pass the per-path check while the
repo still ships two versions of itself.

Second invariant (DD2, 2026-12-30): every SHA-pinned dtolnay/rust-toolchain
step must declare `toolchain:` explicitly. A SHA pin discards the action's
ref-as-selector rule, so the step falls back to the `toolchain` input
default -- whatever branch the pinned SHA came from (nightly branch HEAD
means floating nightly). webauthn-kit lost its `@nightly-2026-12-15` this
way: the `# nightly 2026-12-15` comment kept the intent, the step installed
the latest nightly, and the locked asn1-rs stopped compiling (fixed in
dc0a399). A comment is documentation, not semantics.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

UA = "estate-pin-consistency"


def _headers() -> dict[str, str]:
    """Authenticate when a token is available.

    Scanning 197 repos is ~400 API calls; the anonymous limit is 60/hour, so
    an unauthenticated run cannot finish. CI's GITHUB_TOKEN raises that to
    5,000/hour. Without a token the gate would fail on rate limits rather
    than on drift, which is its own kind of lie.
    """
    import os

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers
# Reusable workflow references look like `owner/repo/.github/workflows/kit.yml@sha`
# and are pins too -- loop 31 proved the original regex was blind to them, which
# is how six templates sat on kit references the gate could not see.
PINS = re.compile(
    r"uses:\s*([\w.-]+/[\w.-]+(?:/[^\s@]+)?)@([0-9a-f]{40})(?:\s*#\s*(\S+))?"
)
# Refs that track a branch by design; two SHAs there are two branches.
MOVING_REFS = {"master", "stable", "main", "release/v1", "nightly"}

# DD2 invariant: SHA-pinned dtolnay usage whose step declares no `toolchain:`
# input. The selector must live in the input because the SHA erased the ref.
DTOLNAY_SHA = re.compile(r"uses:\s*dtolnay/rust-toolchain@[0-9a-f]{40}")
STEP_START = re.compile(r"^\s*-\s+")


def missing_toolchain_lines(text: str) -> list[int]:
    """1-based line numbers of SHA-pinned dtolnay steps with no `toolchain:` input."""
    lines = text.splitlines()
    missing: list[int] = []
    i = 0
    while i < len(lines):
        if DTOLNAY_SHA.search(lines[i]):
            step_indent = len(lines[i]) - len(lines[i].lstrip())
            j = i + 1
            has_toolchain = False
            while j < len(lines):
                line = lines[j]
                # end of the step: a new list item at/below step indent, or any
                # unindented (mapping-level) line
                if line.strip() and (
                    STEP_START.match(line) and len(line) - len(line.lstrip()) <= step_indent
                    or not line[0].isspace()
                ):
                    break
                if re.match(r"\s+toolchain:", line):
                    has_toolchain = True
                j += 1
            if not has_toolchain:
                missing.append(i + 1)
            i = j
        else:
            i += 1
    return missing


def workflow_paths(paths: list[pathlib.Path]) -> list[pathlib.Path]:
    found: list[pathlib.Path] = []
    for path in paths:
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            found.extend(sorted((path / ".github" / "workflows").glob("*.y*ml")))
    return found


def collect(files: list[pathlib.Path]) -> dict[str, dict[str, list[str]]]:
    """action -> sha -> [repo:file] across every file."""
    pins: dict[str, dict[str, list[str]]] = {}
    for wf in files:
        for action, sha, comment in PINS.findall(wf.read_text(encoding="utf-8")):
            if comment and comment in MOVING_REFS:
                continue
            pins.setdefault(action, {}).setdefault(sha, []).append(wf.name)
    return pins


def _fetch_with_retry(url: str, attempts: int = 3) -> "http.client.HTTPResponse":
    """Fetch `url`, retrying connection-level failures.

    The GitHub API and raw CDN alternate between clean answers and connection
    resets under load (measured 2026-10-22 while chasing an llms-links gate
    failure: the same raw URL returned HTTPError 404 and then URLError
    "connection reset" on consecutive probes). HTTPError is a decisive server
    answer and is never retried; only URLError gets the bounded retries.
    """
    last: Exception | None = None
    for _ in range(attempts):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(url, headers=_headers()), timeout=30
            )
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError as error:
            last = error
    raise last if last is not None else urllib.error.URLError("fetch failed")


def fetch_remote(owner: str, repo: str, ref: str = "main") -> list[tuple[str, str]] | None:
    """(filename, source) pairs for one repo's workflows, or None if it has none."""
    url = (
        f"https://api.github.com/repos/{owner}/{repo}/contents/.github/workflows?ref={ref}"
    )
    try:
        with _fetch_with_retry(url) as fh:
            listing = json.loads(fh.read())
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    bodies: list[tuple[str, str]] = []
    for item in listing:
        # A workflows *directory* entry carries download_url: null and would
        # crash urllib -- skip anything that is not a downloadable file.
        download = item.get("download_url")
        if not download or item.get("type") != "file":
            continue
        with _fetch_with_retry(download) as fh:
            bodies.append((item.get("name") or download.rsplit("/", 1)[-1],
                           fh.read().decode("utf-8")))
    return bodies


def repos_from_manifest(manifest: pathlib.Path) -> list[tuple[str, str]]:
    """Loop-owned repos only: those carrying the `# Loop-owned` marker.

    The manifest is the whole estate (~200 repos); the pin invariant is the
    loop's responsibility for the Omni family, the standards repo, and their
    derived e2e repos -- not for every personal repo the owner maintains.
    Enforcing estate-wide would fail on repos this loop has never been asked
    to touch; ignoring them entirely would hide drift in the ones it owns.
    The marker makes the scope explicit and reviewable in one file.
    """
    import yaml

    data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    owner = data.get("owner") or "WyattAu"
    repos = data.get("repos") or {}
    gated: list[tuple[str, str]] = []
    for name, entry in repos.items():
        if isinstance(entry, dict) and entry.get("gated"):
            gated.append((owner, str(name)))
    if not gated:
        raise ValueError(
            f"{manifest}: no repo carries `gated: true` -- refusing to pass vacuously"
        )
    return sorted(gated)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=pathlib.Path, help="local repo roots/files")
    parser.add_argument("--estate", type=pathlib.Path, help="check every repo in this manifest")
    args = parser.parse_args(argv)

    pins: dict[str, dict[str, list[str]]] = {}
    floats: list[str] = []  # where strings: SHA-pinned dtolnay without toolchain input
    scanned = 0
    if args.estate:
        for owner, repo in repos_from_manifest(args.estate):
            bodies = fetch_remote(owner, repo)
            if bodies is None:
                continue
            scanned += 1
            for name, body in bodies:
                for action, sha, comment in PINS.findall(body):
                    if comment and comment in MOVING_REFS:
                        continue
                    pins.setdefault(action, {}).setdefault(sha, []).append(f"{repo}/{name}")
                floats.extend(
                    f"{repo}/{name}:{line}"
                    for line in missing_toolchain_lines(body)
                )
    else:
        if not args.paths:
            parser.error("pass repo roots/files or --estate MANIFEST")
        files = workflow_paths(args.paths)
        scanned = len(files)
        pins = collect(files)
        for wf in files:
            floats.extend(
                f"{wf.name}:{line}" for line in missing_toolchain_lines(wf.read_text(encoding="utf-8"))
            )

    split = {a: v for a, v in pins.items() if len(v) > 1}
    # ACTION-SHA SPLIT (repo-level): normalize every pin to owner/repo before
    # splitting, so a split hidden behind different reusable-workflow subpaths
    # of one repo (or direct-use vs reusable-use) still counts as a split.
    repo_pins: dict[str, dict[str, list[str]]] = {}
    for action, shas in pins.items():
        repo = "/".join(action.split("/")[:2])
        for sha, where in shas.items():
            repo_pins.setdefault(repo, {}).setdefault(sha, []).extend(where)
    repo_split = {a: v for a, v in repo_pins.items() if len(v) > 1}
    distinct = sum(len(v) for v in pins.values())
    if floats:
        print("dtolnay toolchain selector FAILED (SHA pins drop ref-as-selector):",
              file=sys.stderr)
        for where in floats:
            print(f"  {where}: SHA-pinned dtolnay step without explicit "
                  "`toolchain:` input", file=sys.stderr)
        print(
            "\nThe action falls back to its `toolchain` input default, which is\n"
            "whatever branch the pinned SHA came from (nightly branch HEAD ->\n"
            "floating nightly). Pass the selector explicitly, e.g.\n"
            "`with: {toolchain: nightly-2026-12-15}`. webauthn-kit dc0a399.",
            file=sys.stderr,
        )
        return 1
    if split or repo_split:
        print("pin consistency FAILED:", file=sys.stderr)
        for action, shas in sorted(split.items()):
            print(f"  {action}:", file=sys.stderr)
            for sha, where in shas.items():
                print(f"    {sha[:12]}... in {len(where)} file(s): {', '.join(where[:3])}",
                      file=sys.stderr)
        if repo_split:
            per_path_repos = {"/".join(a.split("/")[:2]) for a in split}
            hidden = {a: v for a, v in repo_split.items() if a not in per_path_repos}
            print(
                f"  ACTION-SHA SPLIT (repo-level): {len(repo_split)} action repo(s) "
                f"reference >1 distinct SHA ({len(hidden)} invisible to the "
                "per-path check above):",
                file=sys.stderr,
            )
            for repo, shas in sorted(hidden.items()):
                shas_s = ", ".join(
                    f"{s[:12]}... x{len(w)}" for s, w in sorted(shas.items())
                )
                print(f"    {repo}: {shas_s}", file=sys.stderr)
        print(
            "\nConverge to one SHA per action (one version of the estate's own\n"
            "automation) before shipping. Loop 26 converged 79 such pins.",
            file=sys.stderr,
        )
        return 1

    print(f"pin consistency: {distinct} distinct pins over {len(pins)} actions, "
          f"{scanned} file(s) scanned -- one SHA per action")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
