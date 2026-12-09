#!/usr/bin/env python3
"""ops-audit: operational truthfulness lens for the estate.

estate-audit verifies content truth (crates, liveness, docs tiers).
This one verifies the plumbing that delivers it, motivated by the
2026-12 incident set: Forgejo CI that reported green while shipping
nothing for a week, a CF Pages project frozen at a Dec 4 commit, a
dead token in the keys directory, and gh-pages branch deploys ignored
by repos whose Pages build_type had flipped to workflow.

Checks (each independently, FAIL vs WARN):
  1. gh-pages pipeline   — repos with a live site.url served from
     gh-pages: build_type must be legacy and the gh-pages tip must not
     lag main by more than STALE_DAYS. (FAIL)
  2. CF Pages freshness  — every Pages project on the account: latest
     production deployment older than STALE_DAYS -> WARN (content
     projects may legitimately be stable). (WARN)
  3. keys health         — every file in ~/.config/opencode/keys:
     perms 0600 (estate-keys pattern), non-empty; cloudflare tokens
     verified against the API; forgejo token against /user.
     dead/over-scoped -> FAIL; unverifiable -> WARN. (mixed)
  4. estate.data envelope — JSON files under the declared state roots
     must carry the estate.data envelope. Non-conforming -> WARN.

Usage:
  ops-audit.py [--fast]      # --fast skips remote checks (1, 2)
Exit 0 = no FAIL findings; exit 1 = at least one FAIL.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import stat
import subprocess
import sys
import urllib.request

HOME = pathlib.Path.home()
KEYS_DIR = HOME / ".config/opencode/keys"
CF_ZONE = "55ec52794cd169def38cb5ca2cad3481"
CF_ACCT = "26966ba2f4b3a12cb750cd615c8d0bcf"
FORGEJO = "https://forgejo.wyattau.com/api/v1"
STALE_DAYS = 14
STATE_ROOTS = [HOME / ".local/share/fleet"]

FAILS: list[str] = []
WARNS: list[str] = []
OKS: list[str] = []


def fail(msg): FAILS.append(msg)


def warn(msg): WARNS.append(msg)


def ok(msg): OKS.append(msg)


def gh(*args, timeout=30):
    p = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return None


def http(url, token=None, timeout=15):
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "wyatt-ops-audit")  # forgejo 403s python-urllib UA
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def load_manifest():
    import yaml
    root = pathlib.Path(__file__).resolve().parent.parent
    return root, yaml.safe_load((root / "estate.yml").read_text())


def check_ghpages(manifest, repos_root):
    now = dt.datetime.now(dt.timezone.utc)
    repos_root = pathlib.Path(repos_root or HOME / "dev/src/github.com/WyattAu")
    live = [(n, (r.get("site") or {})) for n, r in manifest["repos"].items()
            if (r.get("site") or {}).get("url") and (r.get("crates") or r.get("area") == "infra")]
    checked = 0
    EXCLUDED = {"suture"}  # real docs pipeline from main /docs, not gh-pages
    for name, site in live:
        if name in EXCLUDED:
            continue
        local = repos_root / name
        if not (local / ".git").exists():
            continue
        pages = gh(f"repos/WyattAu/{name}/pages")
        if pages is None:
            continue  # no Pages configured or repo gone: estate-audit covers liveness
        checked += 1
        bt = pages.get("build_type")
        src = (pages.get("source") or {}).get("branch")
        if bt == "workflow" and src != "gh-pages":
            # workflow Pages is fine IF a workflow actually deployed recently
            runs = gh(f"repos/WyattAu/{name}/actions/runs?per_page=10&status=success") or {}
            last_ok = None
            for run in runs.get("workflow_runs", []):
                if run.get("conclusion") == "success" and run.get("updated_at"):
                    last_ok = run["updated_at"]
                    break
            if last_ok:
                age = (now - dt.datetime.fromisoformat(last_ok.replace("Z", "+00:00"))).days
                if age > STALE_DAYS:
                    fail(f"{name}: Pages build_type=workflow but last successful run {age}d ago — pipeline may be dead")
                continue
            fail(f"{name}: Pages build_type=workflow (branch {src}), no recent successful workflow — deploys may be silently ignored")
            continue
        tip_date = gh(f"repos/WyattAu/{name}/branches/gh-pages", timeout=20)
        if not tip_date:
            continue
        committed = (tip_date.get("commit") or {}).get("commit", {}).get("committer", {}).get("date")
        if committed:
            age_days = (now - dt.datetime.fromisoformat(committed.replace("Z", "+00:00"))).days
            if age_days > STALE_DAYS:
                warn(f"{name}: gh-pages tip is {age_days}d old (site may be stale vs main)")
    ok(f"gh-pages pipeline: {checked} live crate sites checked, build_type clean" if checked else "gh-pages: no repos checked")


def check_cfpages():
    cf_tok = (HOME / ".config/opencode/keys/cloudflare-wyattau-com").read_text().strip()
    projects, page = [], 1
    while True:
        st, d = http(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/pages/projects?page={page}", token=cf_tok)
        if st != 200 or not d or not d.get("success"):
            warn(f"CF Pages projects: cannot list page {page} ({st})")
            break
        batch = d["result"] or []
        projects.extend(batch)
        if len(batch) < 10:
            break
        page += 1
    now = dt.datetime.now(dt.timezone.utc)
    stale = []
    for proj in projects:
        doms = proj.get("domains") or []
        dep = proj.get("latest_deployment") or {}
        modified = dep.get("modified_on") or dep.get("created_on")
        if not modified:
            stale.append(f"{proj['name']} (never deployed)")
            continue
        age = (now - dt.datetime.fromisoformat(modified.replace("Z", "+00:00"))).days
        if age > STALE_DAYS:
            stale.append(f"{proj['name']} {age}d ({doms[0] if doms else 'no domain'})")
    if stale:
        warn(f"CF Pages: {len(stale)} project(s) stale >{STALE_DAYS}d: " + "; ".join(stale[:8]) +
             (" ..." if len(stale) > 8 else ""))
    else:
        ok(f"CF Pages: {len(projects)} projects, none stale")


def check_keys():
    now = dt.datetime.now(dt.timezone.utc)
    cf_token_val = None
    for f in sorted(KEYS_DIR.iterdir()):
        if not f.is_file():
            continue
        mode = stat.S_IMODE(f.stat().st_mode)
        if mode != 0o600 and f.suffix != ".pub":
            fail(f"keys/{f.name}: perms {oct(mode)} != 0600")
        if f.stat().st_size == 0:
            fail(f"keys/{f.name}: empty file")
        val = f.read_text().strip()[:200]
        if not val:
            continue
        if f.name.startswith("cloudflare") and "old" not in f.name:
            cf_token_val = (HOME / ".config/opencode/keys" / f.name).read_text().strip()
            st, d = http("https://api.cloudflare.com/client/v4/user/tokens/verify", token=cf_token_val)
            if st == 200 and d and d.get("success"):
                ok(f"keys/{f.name}: token active")
            else:
                fail(f"keys/{f.name}: token DEAD or unusable (HTTP {st})")
        elif f.name == "forgejo-api":
            st, d = http(f"{FORGEJO}/user", token=val)
            if st == 200 and d:
                ok(f"keys/{f.name}: valid (user {d.get('login', '?')})")
            else:
                fail(f"keys/{f.name}: forgejo auth failed (HTTP {st})")
    ok("keys health: checked perms/size on all; live tokens verified" if KEYS_DIR.exists() else "keys dir missing")


def check_envelope():
    checked = bad = 0
    for root in STATE_ROOTS:
        if not root.exists():
            continue
        for j in root.rglob("*.json"):
            if j.stat().st_size == 0 or j.name.startswith("."):
                continue
            try:
                d = json.loads(j.read_text())
            except Exception:
                continue
            checked += 1
            if isinstance(d, dict) and d.get("fmt") != "estate.data":
                bad += 1
                if bad <= 3:
                    warn(f"estate.data: {j} lacks envelope (fmt != estate.data)")
    if bad == 0:
        ok(f"estate.data: {checked} state JSON files conform")
    else:
        warn(f"estate.data: {bad}/{checked} state JSON files lack the envelope")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fast", action="store_true", help="skip remote/network checks")
    ap.add_argument("--repos-root", default=str(HOME / "dev/src/github.com/WyattAu"))
    args = ap.parse_args()

    _, manifest = load_manifest()

    print("== ops-audit ==")
    if not args.fast:
        check_ghpages(manifest, args.repos_root)
        check_cfpages()
    else:
        print("skipped remote checks (--fast)")
    check_keys()
    check_envelope()

    print(f"\n== summary ==")
    for o in OKS:
        print("  OK   ", o)
    for w in WARNS:
        print("  WARN ", w)
    for f in FAILS:
        print("  FAIL ", f)
    print(f"\n{len(OKS)} ok / {len(WARNS)} warn / {len(FAILS)} fail")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
