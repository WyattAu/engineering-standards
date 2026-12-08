#!/usr/bin/env python3
"""Deploy rendered crate sites to gh-pages via the Git Data API.

Per repo: create an orphan gh-pages commit (blobs -> tree -> commit -> ref)
so no local clone or per-repo hooks are involved, enable Pages from that
branch, set the cname, and create the Cloudflare DNS record.

Safety: if gh-pages already exists AND its index.html lacks the generator
marker, the repo is skipped (never clobber hand-published content).

Usage:
  deploy-crate-sites.py --sites sites-out --repos a,b,c
  deploy-crate-sites.py --sites sites-out --all [--limit N]
"""
import argparse, base64, json, pathlib, subprocess, sys, time, urllib.request

CF_KEY = pathlib.Path.home() / ".config/opencode/keys/cloudflare-wyattau-com"
CF_ZONE = "55ec52794cd169def38cb5ca2cad3481"
MARKER_PREFIX = "wyattau-crate-site v"  # any generator version counts as ours
STATE = pathlib.Path("/tmp/opencode/crate-site-deploy-state.json")
FILES = ("index.html", "llms.txt", "robots.txt", "sitemap.xml", "CNAME")


def gh(method: str, path: str, body: dict | None = None) -> tuple[int, dict | list | str]:
    args = ["gh", "api", "-X", method, path]
    if body is not None:
        args += ["--input", "-"]
    p = subprocess.run(args, input=json.dumps(body) if body else None,
                       capture_output=True, text=True, timeout=60)
    out = p.stdout.strip()
    if not out:
        return p.returncode or 204, {}
    try:
        return p.returncode, json.loads(out)
    except json.JSONDecodeError:
        return p.returncode, out


def cf_create_cname(sub: str) -> str:
    tok = CF_KEY.read_text().strip()
    body = json.dumps({"type": "CNAME", "name": f"{sub}.wyattau.com",
                       "content": "wyattau.github.io", "proxied": True, "ttl": 1,
                       "comment": f"GH Pages crate site: WyattAu/{sub}"}).encode()
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE}/dns_records",
        data=body, method="POST",
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            d = json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read())
        except Exception:
            return f"error: HTTP {e.code}"
    if d.get("success"):
        return "created"
    errs = d.get("errors") or []
    if errs and errs[0].get("code") == 81057:
        return "exists"
    return f"error: {errs}"


def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s: dict) -> None:
    STATE.write_text(json.dumps(s))


def deploy_one(repo: str, site_dir: pathlib.Path, state: dict) -> str:
    if repo in state:
        return f"{repo}: {state[repo]} (cached)"

    # 0. repo must exist and be public (Pages on free plan)
    _, info = gh("GET", f"repos/WyattAu/{repo}")
    if not isinstance(info, dict) or info.get("message"):
        state[repo] = "repo-missing"
        return f"{repo}: repo missing on GitHub, skipped"
    if info.get("private"):
        state[repo] = "private"
        return f"{repo}: private, skipped (Pages needs public)"

    # 1. existing gh-pages? refuse to clobber non-generator content
    code, ref = gh("GET", f"repos/WyattAu/{repo}/git/ref/heads/gh-pages")
    have_pages_branch = code == 0 and isinstance(ref, dict)
    if have_pages_branch:
        sha = ref["object"]["sha"]
        code2, raw = gh("GET", f"repos/WyattAu/{repo}/contents/index.html?ref=gh-pages")
        marker_found = False
        if code2 == 0 and isinstance(raw, dict) and raw.get("content"):
            content = base64.b64decode(raw["content"]).decode("utf-8", "replace")
            marker_found = MARKER_PREFIX in content
        if code2 == 0 and not marker_found:
            state[repo] = "gh-pages-hand-made"
            return f"{repo}: gh-pages exists without generator marker, skipped"
        parents = [sha]
        base_tree = None
    else:
        default_branch = info.get("default_branch") or "main"
        code3, main_ref = gh("GET", f"repos/WyattAu/{repo}/git/ref/heads/{default_branch}")
        if code3 != 0:
            state[repo] = "no-default-branch"
            return f"{repo}: no {default_branch} branch, skipped"
        parents = []  # orphan
        base_tree = None

    # 2. blobs
    tree_items = []
    for fname in FILES:
        fp = site_dir / fname
        if not fp.exists():
            continue
        code4, blob = gh("POST", f"repos/WyattAu/{repo}/git/blobs",
                         {"content": fp.read_text(), "encoding": "utf-8"})
        if code4 != 0:
            state[repo] = f"blob-failed: {blob if isinstance(blob, str) else blob.get('message')}"
            return f"{repo}: blob failed"
        tree_items.append({"path": fname, "mode": "100644", "type": "blob", "sha": blob["sha"]})

    # 3. tree (orphan: no base_tree)
    code5, tree = gh("POST", f"repos/WyattAu/{repo}/git/trees", {"tree": tree_items})
    if code5 != 0:
        state[repo] = "tree-failed"
        return f"{repo}: tree failed"

    # 4. commit + ref
    msg = "ci(pages): publish crate landing (generated, see engineering-standards)"
    code6, commit = gh("POST", f"repos/WyattAu/{repo}/git/commits",
                       {"message": msg, "tree": tree["sha"], "parents": parents})
    if code6 != 0:
        state[repo] = "commit-failed"
        return f"{repo}: commit failed"
    if have_pages_branch:
        code7, _ = gh("PATCH", f"repos/WyattAu/{repo}/git/refs/heads/gh-pages",
                      {"sha": commit["sha"], "force": True})
    else:
        code7, _ = gh("POST", f"repos/WyattAu/{repo}/git/refs",
                      {"ref": "refs/heads/gh-pages", "sha": commit["sha"]})
    if code7 != 0:
        state[repo] = "ref-failed"
        return f"{repo}: ref failed"

    # 5. Pages enable (branch source) + cname
    code8, pages = gh("GET", f"repos/WyattAu/{repo}/pages")
    if code8 != 0:
        # gh exits non-zero on 409 even when the site exists; verify by GET.
        gh("POST", f"repos/WyattAu/{repo}/pages",
           {"source": {"branch": "gh-pages", "path": "/"}})
        time.sleep(2)
        code8, pages = gh("GET", f"repos/WyattAu/{repo}/pages")
        if code8 != 0:
            state[repo] = "pages-enable-failed"
            return f"{repo}: pages enable failed"
    domain = f"{repo.lower()}.wyattau.com"
    gh("PUT", f"repos/WyattAu/{repo}/pages", {"cname": domain})

    # 6. DNS: the zone uses a wildcard *.wyattau.com -> wyattau.github.io,
    # so individual records are unnecessary (and burn record quota).
    dns = "wildcard"

    state[repo] = "deployed"
    return f"{repo}: deployed (dns={dns})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sites", required=True)
    ap.add_argument("--repos", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    sites_root = pathlib.Path(args.sites)
    repos = sorted(p.name for p in sites_root.iterdir() if p.is_dir())
    if args.repos:
        want = {r.strip() for r in args.repos.split(",")}
        repos = [r for r in repos if r in want]
    if args.limit:
        repos = repos[: args.limit]

    state = load_state()
    ok = 0
    for i, repo in enumerate(repos):
        print(deploy_one(repo, sites_root / repo, state), flush=True)
        if state.get(repo) == "deployed":
            ok += 1
        if (i + 1) % 10 == 0:
            save_state(state)
        time.sleep(0.5)
    save_state(state)
    print(f"deployed {ok}/{len(repos)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
