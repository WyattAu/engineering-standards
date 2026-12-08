#!/usr/bin/env python3
"""Deploy an arbitrary built site directory to a repo's gh-pages branch.

Recursive Git Data API deploy: blobs -> tree -> orphan commit (or
force-update an existing generator-owned branch). Never force-updates a
gh-pages branch whose index.html lacks the estate generator marker.

Usage:
  deploy-dist-ghpages.py <repo> <dist-dir> [--branch gh-pages] [--message MSG]
"""
import base64
import json
import pathlib
import subprocess
import sys

MARKER = "wyattau-crate-site"
TEXT_EXT = {".html", ".txt", ".xml", ".json", ".svg", ".css", ".js", ".md", ".webmanifest"}


def gh(method: str, path: str, body=None):
    args = ["gh", "api", "-X", method, path]
    if body is not None:
        args += ["--input", "-"]
    p = subprocess.run(args, input=json.dumps(body) if body is not None else None,
                       capture_output=True, text=True, timeout=60)
    out = p.stdout.strip()
    if not out:
        return p.returncode or 204, {}
    try:
        return p.returncode, json.loads(out)
    except json.JSONDecodeError:
        return p.returncode, out


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("dist", type=pathlib.Path)
    ap.add_argument("--branch", default="gh-pages")
    ap.add_argument("--message", default="ci(pages): deploy site build")
    args = ap.parse_args()

    dist = args.dist
    if not dist.is_dir():
        print(f"dist dir missing: {dist}")
        return 1
    files = sorted(f for f in dist.rglob("*") if f.is_file())
    if not files:
        print("dist is empty")
        return 1

    code, ref = gh("GET", f"repos/WyattAu/{args.repo}/git/ref/heads/{args.branch}")
    have_ref = code == 0 and isinstance(ref, dict)
    parents = []
    if have_ref:
        sha = ref["object"]["sha"]
        code2, raw = gh("GET", f"repos/WyattAu/{args.repo}/contents/index.html?ref={args.branch}")
        if code2 == 0 and isinstance(raw, dict) and raw.get("content"):
            content = base64.b64decode(raw["content"]).decode("utf-8", "replace")
            if MARKER not in content:
                print(f"{args.repo}: {args.branch} exists without generator marker; refusing")
                return 1
        parents = [sha]

    tree_items = []
    for f in files:
        rel = f.relative_to(dist).as_posix()
        if f.suffix in TEXT_EXT:
            body = {"content": f.read_text(errors="replace"), "encoding": "utf-8"}
        else:
            body = {"content": base64.b64encode(f.read_bytes()).decode(), "encoding": "base64"}
        code, blob = gh("POST", f"repos/WyattAu/{args.repo}/git/blobs", body)
        if code != 0:
            print(f"blob failed: {rel}")
            return 1
        tree_items.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})

    code, tree = gh("POST", f"repos/WyattAu/{args.repo}/git/trees", {"tree": tree_items})
    code, commit = gh("POST", f"repos/WyattAu/{args.repo}/git/commits",
                      {"message": args.message, "tree": tree["sha"], "parents": parents})
    if code != 0:
        print("commit failed")
        return 1
    if have_ref:
        code, _ = gh("PATCH", f"repos/WyattAu/{args.repo}/git/refs/heads/{args.branch}",
                     {"sha": commit["sha"], "force": True})
    else:
        code, _ = gh("POST", f"repos/WyattAu/{args.repo}/git/refs",
                     {"ref": f"refs/heads/{args.branch}", "sha": commit["sha"]})
    print(f"{args.repo}: {len(tree_items)} files deployed to {args.branch}")
    return 0 if code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
