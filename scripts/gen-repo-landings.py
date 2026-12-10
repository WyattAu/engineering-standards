#!/usr/bin/env python3
"""gen-repo-landings: give every qualifying WyattAu repo a GitHub Pages site.

Input: /tmp/opencode/pages-full-audit.json (from pages-audit metadata pull).
Targets: public, non-fork repos with Pages disabled. Excludes the org
meta repos. For each:
  1. Render a minimal landing page from repo metadata (name, desc,
     topics, language, homepage) in the estate's dark/gold style.
  2. Create an orphan gh-pages branch carrying it (Git Data API).
  3. Enable Pages from gh-pages (legacy source).
Sites then serve at https://wyattau.github.io/<repo>/ (custom domains
are a separate, opt-in step — ~90 DNS records is its own decision).

Idempotent: skips repos that gained Pages since the audit.
"""
import base64
import concurrent.futures as cf
import datetime as dt
import html
import json
import pathlib
import subprocess
import sys
import time

ORG = "WyattAu"
AUDIT = "/tmp/opencode/pages-full-audit.json"
LOG = "/tmp/opencode/gen-landings.log"


def gh(path, body=None):
    """POST by default: every call here creates resources."""
    args = ["gh", "api", "-X", "POST", path]
    if body is not None:
        args += ["--input", "-"]
    p = subprocess.run(args, input=json.dumps(body) if body else None,
                       capture_output=True, text=True, timeout=40)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"raw": p.stdout}


def gh_get(path):
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=40)
    if p.returncode != 0:
        return None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"raw": p.stdout}


def b64(s):
    return base64.b64encode(s.encode()).decode()


def render(name, desc, topics, homepage, updated):
    d = html.escape(desc or f"{name} — part of the WyattAu estate.")
    t = html.escape(name)
    chips = "".join(f'<span class="chip">{html.escape(x)}</span>' for x in topics[:6])
    topic_html = f'<div class="chips">{chips}</div>' if chips else ""
    link = (f'<a class="btn" href="{html.escape(homepage)}">Homepage →</a>'
            if homepage else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t} | WyattAu</title>
<meta name="description" content="{d}">
<style>
:root {{ color-scheme: dark; }}
body {{ margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center;
  background:#0a0f1c; color:#e6ecf5; font:16px/1.6 ui-sans-serif,system-ui,sans-serif; }}
.card {{ max-width:640px; padding:48px 40px; border:1px solid rgba(201,168,108,.25);
  background:rgba(255,255,255,.02); }}
h1 {{ margin:0 0 12px; font-size:1.9rem; letter-spacing:-0.02em; }}
.org {{ font:600 11px/1 ui-monospace,monospace; text-transform:uppercase; letter-spacing:.18em;
  color:#c9a86c; display:block; margin-bottom:16px; }}
p {{ color:#9fb0c8; margin:12px 0 20px; }}
.chips {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:20px; }}
.chip {{ font:500 11px/1 ui-monospace,monospace; padding:5px 10px; border:1px solid rgba(201,168,108,.3);
  color:#c9a86c; }}
.btn {{ display:inline-block; padding:10px 18px; border:1px solid rgba(201,168,108,.45);
  color:#c9a86c; text-decoration:none; font:600 13px/1 ui-monospace,monospace; margin-right:8px; }}
.meta {{ margin-top:28px; font:12px ui-monospace,monospace; color:#5a6b84; }}
a.plain {{ color:#9fb0c8; }}
</style></head>
<body><div class="card">
<span class="org">WyattAu · {updated[:10]}</span>
<h1>{t}</h1>
<p>{d}</p>
{topic_html}
<a class="btn" href="https://github.com/{ORG}/{t}">Source on GitHub →</a> {link}
<p class="meta">Part of the <a class="plain" href="https://wyattsnotes.wyattau.com/hub/">WyattAu estate</a>
 · <a class="plain" href="https://wyattau.com/">wyattau.com</a> · {dt.date.today().isoformat()}</p>
</div></body></html>"""


def adopt(name):
    if gh_get(f"repos/{ORG}/{name}/pages") is not None:
        return f"SKIP {name} (Pages already enabled)"
    r = gh_get(f"repos/{ORG}/{name}") or {}
    topics = (gh_get(f"repos/{ORG}/{name}/topics") or {}).get("names", [])
    homepage = r.get("homepage") or ""
    updated = (r.get("pushed_at") or dt.datetime.now(dt.timezone.utc).isoformat())
    page = render(name, r.get("description"), topics, homepage, updated)

    blob = gh(f"repos/{ORG}/{name}/git/blobs", {"content": b64(page), "encoding": "base64"})
    if not blob or "sha" not in blob:
        return f"FAIL {name} (blob create)"
    tree = gh(f"repos/{ORG}/{name}/git/trees", {
        "tree": [{"path": "index.html", "mode": "100644", "type": "blob", "sha": blob["sha"]}]})
    if not tree or "sha" not in tree:
        return f"FAIL {name} (tree create)"
    commit = gh(f"repos/{ORG}/{name}/git/commits", {
        "message": "landing: repo landing page (gen-repo-landings)", "tree": tree["sha"]})
    if not commit or "sha" not in commit:
        return f"FAIL {name} (commit create)"
    ref = gh(f"repos/{ORG}/{name}/git/refs", {"ref": "refs/heads/gh-pages", "sha": commit["sha"]})
    if not ref:
        return f"FAIL {name} (ref create)"
    en = gh(f"repos/{ORG}/{name}/pages", {"source": {"branch": "gh-pages", "path": "/"}})
    if en is None:
        return f"WARN {name} (pages enable failed — enable manually)"
    return f"OK {name}"


def main():
    if len(sys.argv) > 1:
        targets = [sys.argv[1]]
    else:
        audit = json.load(open(AUDIT))
        targets = [r["name"] for r in audit
                   if not r["pages"] and not r["fork"] and not r["private"]
                   and r["name"] not in ("WyattAu", ".github")]
    print(f"{len(targets)} repos to provision")
    log = open(LOG, "w")
    done = 0
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        for res in ex.map(adopt, targets):
            log.write(res + "\n")
            log.flush()
            done += 1
            if done % 20 == 0:
                log.write(f"-- {done}/{len(targets)}\n")
                log.flush()
    log.write(f"=== DONE {done} ===\n")
    log.close()


if __name__ == "__main__":
    sys.exit(main())
