#!/usr/bin/env python3
"""check-readmes: README content-quality audit across a GitHub org.

Per-repo checks (default branch unless noted):
  R1 missing README         GET /repos/{org}/{repo}/readme returns 404
  R2 em/en dash             U+2014 (em) or U+2013 (en) in the README body
  R3 emoji                  decorative unicode ranges (EMOJI_RANGES)
  R4 dead external links    unique http(s) URLs from markdown links and
                            images; HEAD then GET, 10s timeout; 404, 410
                            and 5xx are dead; 429/rate-limit/timeouts are
                            skipped and noted, never counted as dead
  R5 broken relative links  non-http targets resolved against the README
                            directory and verified via the contents API
  R6 stale CI badges        image badge referencing an actions workflow
                            whose file is absent from .github/workflows
  R7 long read              over 400 lines (informational)

Usage:
  check-readmes.py sweep  --org WyattAu --json findings.json \
                          [--repos names.txt] [--workers 8]
  check-readmes.py report --json findings.json --doc audit.md
  check-readmes.py all    --org WyattAu --json findings.json --doc audit.md

Auth: gh CLI token via `gh auth token`. Stdlib only.
Output: JSON holds the raw evidence; the doc is the human report. The doc
scrubs em/en dashes so it never violates DOC-STYLE itself.
Exit: 0 ok, 2 usage error.
"""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import posixpath
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed

API = "https://api.github.com"
UA = "wyattau-check-readmes/1.0 (org README audit)"
API_VERSION = "2022-11-28"
LONG_READ_LINES = 400
MAX_EXTERNAL_PER_REPO = 40
MAX_API_ATTEMPTS = 4
MAX_RATE_WAIT_S = 120

EM_DASH = "\u2014"
EN_DASH = "\u2013"

EMOJI_RANGES = (
    (0x1F300, 0x1FAFF),  # misc symbols, pictographs, supplementary
    (0x1F600, 0x1F64F),  # emoticons
    (0x1F680, 0x1F6FF),  # transport and map
    (0x2600, 0x27BF),    # misc symbols, dingbats
    (0x2B00, 0x2BFF),    # misc symbols and arrows
    (0xFE0F, 0xFE0F),    # variation selector-16
    (0x2190, 0x21FF),    # arrows
)

BADGE_HOSTS = (
    "img.shields.io", "shields.io", "badgen.net", "travis-ci.org",
    "travis-ci.com", "circleci.com", "appveyor", "codecov.io",
    "snyk.io", "libraries.io", "deepwiki",
)
CI_BADGE_RE = re.compile(
    r"github\.com/[^/\s]+/[^/\s]+/actions/workflows/([^/\s)]+\.ya?ml)/badge",
    re.IGNORECASE,
)
LINK_RE = re.compile(
    r"(!?)\[([^\]\n]*)\]\(\s*(<[^\s>]+>|[^\s)]+)(?:\s+\"[^\"]*\")?\s*\)"
)
# badge form: outer link wrapping an image, [![alt](img)](target)
NESTED_LINK_RE = re.compile(
    r"\[!\[([^\]\n]*)\]\(\s*(<[^\s>]+>|[^\s)]+)(?:\s+\"[^\"]*\")?\s*\)"
    r"\]\(\s*(<[^\s>]+>|[^\s)]+)(?:\s+\"[^\"]*\")?\s*\)"
)


def strip_url(raw: str) -> str:
    raw = raw.strip()
    return raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


# ---------------------------------------------------------------- plumbing

def gh_token() -> str:
    try:
        raw = subprocess.check_output(["gh", "auth", "token"], text=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        sys.exit("error: cannot read a token via `gh auth token`")
    token = raw.strip()
    if not token:
        sys.exit("error: `gh auth token` returned an empty token")
    return token


class Api:
    """GitHub REST caller with rate-limit backoff. Thread-safe counters."""

    def __init__(self, token: str) -> None:
        self.token = token
        self.lock = threading.Lock()
        self.calls = 0
        self.rate_waits = 0

    def get(self, path: str, params: dict | None = None):
        """Return (status, decoded-json-or-None). status None = network fail."""
        url = API + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        for attempt in range(MAX_API_ATTEMPTS):
            try:
                req = urllib.request.Request(url, headers={
                    "Authorization": f"Bearer {self.token}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": UA,
                    "X-GitHub-Api-Version": API_VERSION,
                })
                with urllib.request.urlopen(req, timeout=20) as resp:
                    with self.lock:
                        self.calls += 1
                    return resp.status, json.load(resp)
            except urllib.error.HTTPError as exc:
                with self.lock:
                    self.calls += 1
                if exc.code in (403, 429):
                    with self.lock:
                        self.rate_waits += 1
                    retry_after = exc.headers.get("Retry-After")
                    if retry_after and retry_after.isdigit():
                        time.sleep(min(int(retry_after), MAX_RATE_WAIT_S) + 1)
                    else:
                        reset = exc.headers.get("X-RateLimit-Reset")
                        wait = 20 * (attempt + 1)
                        if reset and reset.isdigit():
                            wait = max(2, min(
                                int(reset) - int(time.time()) + 2,
                                MAX_RATE_WAIT_S,
                            ))
                        time.sleep(wait)
                    continue
                return exc.code, None
            except (urllib.error.URLError, socket.timeout, TimeoutError,
                    ConnectionError, ssl.SSLError, json.JSONDecodeError):
                if attempt >= MAX_API_ATTEMPTS - 1:
                    return None, None
                time.sleep(2 * (attempt + 1))
        return None, None


def fetch_universe(api: Api, org: str):
    """One paginated listing; archived and forks filtered out."""
    repos, page = [], 1
    while True:
        status, data = api.get(f"/users/{org}/repos", {
            "per_page": 100, "page": page, "type": "owner",
        })
        if status != 200 or data is None:
            sys.exit(f"error: repo listing page {page} failed (status {status})")
        if not data:
            break
        repos.extend(data)
        page += 1
    kept = [r for r in repos if not r.get("archived") and not r.get("fork")]
    return kept, len(repos) - len(kept)


# ----------------------------------------------------------------- checks

def strip_code(text: str) -> str:
    text = FENCE_RE.sub(" ", text)
    return INLINE_CODE_RE.sub(" ", text)


def find_emoji(text: str):
    found = []
    for ch in text:
        cp = ord(ch)
        if any(lo <= cp <= hi for lo, hi in EMOJI_RANGES) and ch not in found:
            found.append(ch)
    return found


def is_badge_url(url: str) -> bool:
    low = url.lower()
    return any(host in low for host in BADGE_HOSTS) or "badge" in low


def check_external(url: str):
    """Return dict(url, verdict, status). verdict: ok|dead|skip."""
    last = None
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={
                "User-Agent": UA,
                "Accept": "*/*",
            })
            if method == "GET":
                req.add_header("Range", "bytes=0-2048")
            with urllib.request.urlopen(req, timeout=10) as resp:
                code = resp.status
                if code < 300:
                    return {"url": url, "verdict": "ok", "status": code}
                last = code
        except urllib.error.HTTPError as exc:
            code = exc.code
            if code == 429:
                return {"url": url, "verdict": "skip", "status": code,
                        "reason": "http 429"}
            if code == 405 and method == "HEAD":
                continue  # HEAD unsupported: retry as GET
            if code in (404, 410):
                return {"url": url, "verdict": "dead", "status": code}
            if 500 <= code < 600:
                return {"url": url, "verdict": "dead", "status": code}
            last = code
        except (urllib.error.URLError, socket.timeout, TimeoutError,
                ConnectionError, ssl.SSLError, ValueError) as exc:
            if method == "HEAD":
                continue  # fall back to GET before declaring unreachable
            return {"url": url, "verdict": "skip", "status": None,
                    "reason": f"unreachable: {type(exc).__name__}"}
    return {"url": url, "verdict": "unclear", "status": last,
            "reason": "not classifiable as dead"}


def resolve_relative(target: str, readme_dir: str) -> str | None:
    path = target.split("#", 1)[0].split("?", 1)[0]
    path = urllib.parse.unquote(path).strip()
    if not path:
        return None
    if path.startswith("/"):
        path = path.lstrip("/")
    else:
        path = posixpath.normpath(posixpath.join(readme_dir, path))
    path = path.strip("/")
    return path or None


def list_workflow_files(api: Api, org: str, name: str, branch: str):
    status, data = api.get(f"/repos/{org}/{name}/contents/.github/workflows",
                           {"ref": branch})
    if status == 200 and isinstance(data, list):
        return {item.get("name") for item in data}
    return None  # 404 (no workflows dir) or fetch failure


def audit_repo(api: Api, org: str, meta: dict) -> dict:
    name = meta["name"]
    branch = meta.get("default_branch") or "main"
    rec = {
        "repo": f"{org}/{name}", "default_branch": branch,
        "readme_exists": False, "readme_path": None,
        "em_dash_count": 0, "en_dash_count": 0, "emoji": [],
        "lines": 0, "words": 0, "long_read": False,
        "external_unique": 0, "external_checked": 0, "external_capped": False,
        "dead_links": [], "skipped_links": [], "unclear_links": [],
        "relative_links": 0, "broken_relative": [],
        "badges": 0, "ci_badges": 0, "stale_badges": [],
        "workflows_present": None, "error": None,
    }
    status, data = api.get(f"/repos/{org}/{name}/readme")
    if status == 404:
        return rec
    if status != 200 or not isinstance(data, dict):
        rec["error"] = f"readme fetch status {status}"
        return rec
    rec["readme_exists"] = True
    rec["readme_path"] = data.get("path")
    try:
        text = base64.b64decode(data.get("content") or "").decode(
            "utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001 - report, never crash the sweep
        rec["error"] = f"decode failed: {exc}"
        return rec

    # R2 dashes, R3 emoji, R7 size (full body, code included)
    rec["em_dash_count"] = text.count(EM_DASH)
    rec["en_dash_count"] = text.count(EN_DASH)
    rec["emoji"] = find_emoji(text)
    rec["lines"] = text.count("\n") + (0 if text.endswith("\n") else 1) \
        if text else 0
    rec["words"] = len(text.split())
    rec["long_read"] = rec["lines"] > LONG_READ_LINES

    # Link extraction on code-stripped body. Nested badge links are pulled
    # out first (the outer link swallows the inner image in a naive scan),
    # yielding the badge image and the outer target as separate entries.
    body = strip_code(text)
    links = []  # (is_image, url)

    def cut_nested(match):
        links.append((True, strip_url(match.group(2))))
        links.append((False, strip_url(match.group(3))))
        return " " * (match.end() - match.start())

    body = NESTED_LINK_RE.sub(cut_nested, body)
    for match in LINK_RE.finditer(body):
        is_image = match.group(1) == "!"
        links.append((is_image, strip_url(match.group(3))))

    seen_urls, externals, relatives = set(), [], []
    for is_image, url in links:
        low = url.lower()
        if low.startswith(("http://", "https://")):
            if url not in seen_urls:
                seen_urls.add(url)
                externals.append((is_image, url))
        elif low.startswith(("#", "mailto:", "javascript:", "data:")) or not url:
            continue
        else:
            relatives.append(url)

    rec["external_unique"] = len(externals)
    if len(externals) > MAX_EXTERNAL_PER_REPO:
        rec["external_capped"] = True
        externals = externals[:MAX_EXTERNAL_PER_REPO]

    # R4 external health (inner pool; HEAD/GET results are independent)
    results = {}

    def run(pair):
        return pair[1], check_external(pair[1])

    with ThreadPoolExecutor(max_workers=4) as pool:
        for fut in as_completed([pool.submit(run, p) for p in externals]):
            url, res = fut.result()
            results[url] = res
    rec["external_checked"] = len(results)
    for res in results.values():
        verdict = res["verdict"]
        if verdict == "dead":
            rec["dead_links"].append(
                {"url": res["url"], "status": res["status"]})
        elif verdict == "skip":
            rec["skipped_links"].append(
                {"url": res["url"], "reason": res.get("reason")})
        elif verdict == "unclear":
            rec["unclear_links"].append(
                {"url": res["url"], "status": res["status"]})

    # R5 relative links against the repo
    readme_dir = posixpath.dirname(rec["readme_path"] or "README.md")
    rel_seen = set()
    for target in relatives:
        path = resolve_relative(target, readme_dir)
        if not path or path in rel_seen:
            continue
        rel_seen.add(path)
        rec["relative_links"] += 1
        status, _ = api.get(
            f"/repos/{org}/{name}/contents/{urllib.parse.quote(path, safe='/')}",
            {"ref": branch})
        if status == 404:
            rec["broken_relative"].append({"target": path, "from": target})
        elif status != 200:
            rec["skipped_links"].append(
                {"url": target, "reason": f"contents api status {status}"})

    # R6 badges and stale CI badges
    ci_refs = set()
    for is_image, url in externals:
        if is_image and is_badge_url(url):
            rec["badges"] += 1
        m = CI_BADGE_RE.search(url)
        if m:
            rec["ci_badges"] += 1
            ci_refs.add(m.group(1))
    if ci_refs:
        files = list_workflow_files(api, org, name, branch)
        rec["workflows_present"] = files is not None
        if files is not None:
            for wf in sorted(ci_refs):
                if wf not in files:
                    rec["stale_badges"].append({"workflow": wf})
    return rec


# ------------------------------------------------------------------ sweep

def sweep(args) -> dict:
    api = Api(gh_token())
    universe, filtered = fetch_universe(api, args.org)
    if args.repos:
        wanted = {ln.strip() for ln in open(args.repos, encoding="utf-8")
                  if ln.strip()}
        universe = [r for r in universe if r["name"] in wanted]
    print(f"universe: {len(universe)} repos "
          f"({filtered} archived/fork skipped)", file=sys.stderr)

    started = time.time()
    records, done = [], 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(audit_repo, api, args.org, m): m
                   for m in universe}
        for fut in as_completed(futures):
            try:
                rec = fut.result()
            except Exception as exc:  # noqa: BLE001 - keep the sweep alive
                rec = {"repo": f"{args.org}/{futures[fut]['name']}",
                       "error": f"audit crash: {exc}"}
            records.append(rec)
            done += 1
            print(f"[{done}/{len(universe)}] {rec['repo']} "
                  f"ok={rec.get('readme_exists', False)} "
                  f"dead={len(rec.get('dead_links', []))} "
                  f"err={rec.get('error')}", file=sys.stderr)
    duration = round(time.time() - started, 1)
    records.sort(key=lambda r: r["repo"])
    result = {
        "tool": "scripts/check-readmes.py",
        "generated_at": datetime.datetime.now(
            datetime.timezone.utc).isoformat(timespec="seconds"),
        "org": args.org,
        "universe": len(universe),
        "archived_fork_skipped": filtered,
        "duration_s": duration,
        "api_calls": api.calls,
        "rate_limit_waits": api.rate_waits,
        "repos": records,
    }
    with open(args.json, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1, ensure_ascii=False)
    print(f"wrote {args.json} ({len(records)} repos, {duration}s, "
          f"{api.calls} api calls, {api.rate_waits} rate waits)",
          file=sys.stderr)
    return result


# ----------------------------------------------------------------- report

def summarize(data: dict) -> dict:
    repos = data["repos"]
    s = {
        "repos_total": data["universe"],
        "archived_fork_skipped": data["archived_fork_skipped"],
        "repos_with_readme": sum(1 for r in repos if r.get("readme_exists")),
        "missing_readme": [r["repo"] for r in repos
                           if r.get("readme_exists") is False and not r.get("error")],
        "em_dash_repos": [r["repo"] for r in repos if r.get("em_dash_count")],
        "en_dash_repos": [r["repo"] for r in repos if r.get("en_dash_count")],
        "emoji_repos": [r for r in repos if r.get("emoji")],
        "dead_link_rows": [
            {"repo": r["repo"], **d} for r in repos for d in r.get("dead_links", [])],
        "broken_rel_rows": [
            {"repo": r["repo"], **d} for r in repos
            for d in r.get("broken_relative", [])],
        "stale_badge_rows": [
            {"repo": r["repo"], **d} for r in repos
            for d in r.get("stale_badges", [])],
        "long_reads": [{"repo": r["repo"], "lines": r["lines"],
                        "words": r["words"]} for r in repos
                       if r.get("long_read")],
        "skipped_link_rows": [
            {"repo": r["repo"], **d} for r in repos
            for d in r.get("skipped_links", [])],
        "badges_total": sum(r.get("badges", 0) for r in repos),
        "ci_badges_total": sum(r.get("ci_badges", 0) for r in repos),
        "external_checked": sum(r.get("external_checked", 0) for r in repos),
        "external_dead": sum(len(r.get("dead_links", [])) for r in repos),
        "external_skipped": sum(len(r.get("skipped_links", []))
                                for r in repos),
        "errors": [r for r in repos if r.get("error")],
        "api_calls": data["api_calls"],
        "rate_limit_waits": data["rate_limit_waits"],
        "duration_s": data["duration_s"],
    }
    return s


def cell(value) -> str:
    text = str(value)
    return (text.replace("|", "\\|")
                .replace(EM_DASH, "-").replace(EN_DASH, "-")
                .replace("\n", " "))


def md_table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    out.extend("| " + " | ".join(cell(c) for c in row) + " |" for row in rows)
    return "\n".join(out)


def render(data: dict) -> str:
    org, s = data["org"], summarize(data)
    today = data["generated_at"][:10]
    L = []  # doc lines
    L.append(f"# README Audit: {org} ({today})")
    L.append("")
    L.append(f"Generated by `{data['tool']}` from evidence JSON of "
             f"{data['generated_at']}. Universe: public repos of the org, "
             f"archived and forks excluded ({s['archived_fork_skipped']} "
             f"skipped). Dead link = HTTP 404, 410 or 5xx on HEAD then GET "
             f"(10s timeout); 429, rate limits and network timeouts are "
             f"skipped and noted, never counted. Relative links verified "
             f"through the contents API against the default branch. Fenced "
             f"code blocks are stripped before link extraction, so examples "
             f"inside code fences are never findings.")
    L.append("")
    L.append("## Summary")
    L.append("")
    L.append(md_table(
        ["metric", "value"],
        [
            ["repos in universe", s["repos_total"]],
            ["readme present", s["repos_with_readme"]],
            ["missing README", len(s["missing_readme"])],
            ["repos with em dash (U+2014)", len(s["em_dash_repos"])],
            ["repos with en dash (U+2013)", len(s["en_dash_repos"])],
            ["repos with emoji", len(s["emoji_repos"])],
            ["dead external links", len(s["dead_link_rows"])],
            ["repos with dead links",
             len({r["repo"] for r in s["dead_link_rows"]})],
            ["broken relative links", len(s["broken_rel_rows"])],
            ["stale CI badges", len(s["stale_badge_rows"])],
            ["badge URLs inventoried", s["badges_total"]],
            ["CI badges inventoried", s["ci_badges_total"]],
            ["long reads (over 400 lines)", len(s["long_reads"])],
            ["external URLs checked", s["external_checked"]],
            ["external URLs skipped (rate limit or timeout)",
             s["external_skipped"]],
            ["repos with fetch errors", len(s["errors"])],
        ]))
    L.append("")
    L.append(f"Runtime: {s['duration_s']}s, {s['api_calls']} API calls, "
             f"{s['rate_limit_waits']} rate-limit waits.")
    L.append("")

    if s["missing_readme"]:
        L.append("## Missing README")
        L.append("")
        L.append(", ".join(f"`{r}`" for r in s["missing_readme"]))
        L.append("")

    if s["em_dash_repos"] or s["en_dash_repos"]:
        L.append("## Em dash and en dash (U+2014, U+2013)")
        L.append("")
        by_name = {r["repo"]: r for r in data["repos"]}
        rows = []
        for repo in sorted(set(s["em_dash_repos"]) | set(s["en_dash_repos"])):
            r = by_name[repo]
            rows.append([repo, r["em_dash_count"], r["en_dash_count"]])
        L.append(md_table(["repo", "em (U+2014)", "en (U+2013)"], rows))
        L.append("")

    if s["emoji_repos"]:
        L.append("## Emoji")
        L.append("")
        rows = [[r["repo"], " ".join(
            f"`{ch}` U+{ord(ch):04X}" for ch in r["emoji"])]
            for r in s["emoji_repos"]]
        L.append(md_table(["repo", "characters found"], rows))
        L.append("")

    if s["dead_link_rows"]:
        L.append("## Dead links")
        L.append("")
        L.append(md_table(["repo", "url", "status"],
                          [[r["repo"], f"`{r['url']}`", r["status"]]
                           for r in s["dead_link_rows"]]))
        L.append("")

    if s["broken_rel_rows"]:
        L.append("## Broken relative links")
        L.append("")
        L.append(md_table(["repo", "resolved path", "as written"],
                          [[r["repo"], r["target"], r["from"]]
                           for r in s["broken_rel_rows"]]))
        L.append("")

    if s["stale_badge_rows"]:
        L.append("## Stale CI badges")
        L.append("")
        L.append("Badge references a workflow file that no longer exists "
                 "under `.github/workflows/`.")
        L.append("")
        L.append(md_table(["repo", "missing workflow"],
                          [[r["repo"], f"`{r['workflow']}`"]
                           for r in s["stale_badge_rows"]]))
        L.append("")

    if s["long_reads"]:
        L.append("## Long reads (informational)")
        L.append("")
        L.append(md_table(["repo", "lines", "words"], s["long_reads"]))
        L.append("")

    profile_name = f"{org}/{org}"
    profile = next((r for r in data["repos"] if r["repo"] == profile_name),
                   None)
    L.append(f"## Profile README: {profile_name}")
    L.append("")
    if profile is None:
        L.append("Not present in the audited universe.")
    elif not profile.get("readme_exists"):
        L.append("Finding: profile README is missing (404).")
    else:
        prof_rows = [
            ["path", profile.get("readme_path")],
            ["lines / words",
             f"{profile['lines']} / {profile['words']}"],
            ["long read", "yes" if profile["long_read"] else "no"],
            ["em dash (U+2014)", profile["em_dash_count"]],
            ["en dash (U+2013)", profile["en_dash_count"]],
            ["emoji", " ".join(f"{ch} (U+{ord(ch):04X})"
                               for ch in profile["emoji"]) or "none"],
            ["badges inventoried", profile["badges"]],
            ["CI badges", profile["ci_badges"]],
            ["stale CI badges",
             ", ".join(d["workflow"] for d in profile["stale_badges"])
             or "none"],
            ["dead external links",
             ", ".join(f"`{d['url']}` ({d['status']})"
                       for d in profile["dead_links"]) or "none"],
            ["broken relative links",
             ", ".join(d["target"] for d in profile["broken_relative"])
             or "none"],
            ["skipped link checks",
             "; ".join(f"`{d['url']}` ({d['reason']})"
                       for d in profile["skipped_links"]) or "none"],
            ["errors", profile.get("error") or "none"],
        ]
        L.append(md_table(["check", "result"], prof_rows))
    L.append("")

    if s["skipped_link_rows"]:
        L.append("## Skipped checks (not findings)")
        L.append("")
        L.append(md_table(["repo", "url", "reason"], s["skipped_link_rows"]))
        L.append("")

    if s["errors"]:
        L.append("## Fetch errors")
        L.append("")
        L.append(md_table(["repo", "error"],
                          [[r["repo"], r["error"]] for r in s["errors"]]))
        L.append("")

    clean = [r["repo"] for r in data["repos"]
             if r.get("readme_exists") and not r.get("em_dash_count")
             and not r.get("en_dash_count") and not r.get("emoji")
             and not r.get("dead_links") and not r.get("broken_relative")
             and not r.get("stale_badges") and not r.get("long_read")
             and not r.get("error")]
    L.append(f"## Clean ({len(clean)} repos)")
    L.append("")
    L.append(", ".join(f"`{r}`" for r in clean))
    L.append("")
    L.append("Raw evidence: JSON produced by the sweep command of "
             "`scripts/check-readmes.py` (rerun the sweep to regenerate).")
    return "\n".join(L) + "\n"


def report(args) -> None:
    with open(args.json, encoding="utf-8") as fh:
        data = json.load(fh)
    doc = render(data)
    if EM_DASH in doc or EN_DASH in doc:  # defence in depth; cell() scrubs
        doc = doc.replace(EM_DASH, "-").replace(EN_DASH, "-")
    with open(args.doc, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(f"wrote {args.doc} ({len(doc.splitlines())} lines)", file=sys.stderr)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--org", default="WyattAu")
        sp.add_argument("--json", required=True, help="findings JSON path")
        sp.add_argument("--repos", help="optional file of repo names to audit")

    sp_sweep = sub.add_parser("sweep", help="audit the org, write JSON")
    common(sp_sweep)
    sp_sweep.add_argument("--workers", type=int, default=8)

    sp_report = sub.add_parser("report", help="render JSON into the md doc")
    sp_report.add_argument("--json", required=True)
    sp_report.add_argument("--doc", required=True)

    sp_all = sub.add_parser("all", help="sweep then report")
    common(sp_all)
    sp_all.add_argument("--workers", type=int, default=8)
    sp_all.add_argument("--doc", required=True)

    args = p.parse_args(argv)
    if args.cmd == "sweep":
        sweep(args)
    elif args.cmd == "report":
        report(args)
    else:
        sweep(args)
        report(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
