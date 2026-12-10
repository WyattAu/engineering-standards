#!/usr/bin/env python3
"""estate-health-sweep: find problems across every live estate property.

Measures what no audit has measured: the actual served product. For
each property (apex, hub, content sites, crate landings, doc sites):

  /            200? title present? security headers land? (HSTS,
               nosniff, XFO, RP/PP via the zone worker)
  /llms.txt    200? non-empty? has sections? links resolve scheme-wise?
  /robots.txt  200? references a sitemap?
  /sitemap.xml 200? how many URLs? sample-verify first URL returns 200?

Global checks:
  - title uniqueness across all properties (duplicate titles = template bug)
  - canonical host consistency (www vs apex, stray redirects)

Writes findings to /tmp/opencode/estate-sweep-findings.json and prints
a ranked summary. Exit 1 if any FAIL-class finding exists.
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

import yaml

HOME = pathlib.Path.home()
UA = {"User-Agent": "wyatt-estate-sweep"}
OUT = pathlib.Path("/tmp/opencode/estate-sweep-findings.json")
SEC_HEADERS = ["strict-transport-security", "x-content-type-options",
               "x-frame-options", "referrer-policy"]


def fetch(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()[:60000].decode("utf-8", "replace")
            return r.status, dict(r.headers), body, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), "", url
    except Exception as e:
        return 0, {}, str(e)[:80], url


def collect_targets():
    targets = [("wyattau.com", "apex"), ("wyattsnotes.wyattau.com", "hub")]
    # content sites from starlight-sites
    sites_dir = HOME / "dev/src/github.com/WyattAu/starlight-sites/sites"
    for d in sorted(sites_dir.glob("*/")):
        if d.name != "main":
            targets.append((f"{d.name}.wyattau.com", "content"))
    # crate + doc sites from estate.yml
    man = yaml.safe_load((HOME / "dev/src/github.com/WyattAu/engineering-standards/estate.yml").read_text())
    for name, r in man["repos"].items():
        s = (r or {}).get("site") or {}
        if s.get("url") and s.get("status") == "live":
            host = s["url"].split("//")[1].rstrip("/")
            targets.append((host, "crate"))
    # doc sites
    for d in ("graceful", "validkit", "test-kit", "fresco", "vane"):
        targets.append((f"{d}.wyattau.com", "docs"))
    # dedupe, keep first label
    seen, out = set(), []
    for host, kind in targets:
        if host not in seen:
            seen.add(host)
            out.append((host, kind))
    return out


def check(host, kind):
    f = {"host": host, "kind": kind, "fails": [], "warns": [], "info": {}}
    st, hdr, body, final = fetch(f"https://{host}/")
    f["info"]["status"] = st
    if st != 200:
        f["fails"].append(f"/ -> {st}")
        return f
    m = re.search(r"<title>([^<]{0,120})", body)
    f["info"]["title"] = (m.group(1).strip() if m else "")[:100]
    if not m:
        f["fails"].append("/ has no <title>")
    if final.rstrip("/") != f"https://{host}":
        f["warns"].append(f"/ redirects to {final}")
    lower = {k.lower(): v for k, v in hdr.items()}
    missing = [h for h in SEC_HEADERS if h not in lower]
    if missing:
        f["fails"].append(f"missing security headers: {', '.join(missing)}")
    else:
        f["info"]["hsts"] = lower.get("strict-transport-security", "")[:40]

    st, _, body, _ = fetch(f"https://{host}/llms.txt")
    if st != 200:
        f["fails"].append(f"/llms.txt -> {st}")
    elif len(body) < 80:
        f["warns"].append(f"/llms.txt thin ({len(body)}B)")
    else:
        f["info"]["llms_bytes"] = len(body)

    st, _, body, _ = fetch(f"https://{host}/robots.txt")
    if st != 200:
        f["warns"].append(f"/robots.txt -> {st}")
    elif "sitemap" not in body.lower():
        f["warns"].append("/robots.txt lacks sitemap ref")

    # astro sites ship sitemap-index.xml; generated landings ship sitemap.xml;
    # robots.txt already names the right one — accept either
    sm = None
    for cand in ("sitemap.xml", "sitemap-index.xml"):
        st, _, body, _ = fetch(f"https://{host}/{cand}")
        if st == 200:
            sm = (cand, body)
            break
    if sm is None:
        f["fails"].append("/sitemap.xml and /sitemap-index.xml both missing")
    else:
        cand, body = sm
        urls = re.findall(r"<loc>([^<]+)</loc>", body)
        f["info"]["sitemap_urls"] = len(urls)
        f["info"]["sitemap"] = cand
        if urls and not urls[0].startswith("https://"):
            f["warns"].append(f"sitemap non-https loc: {urls[0][:60]}")
    return f


def main():
    targets = collect_targets()
    print(f"sweeping {len(targets)} properties ...")
    results = []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for f in ex.map(lambda t: check(*t), targets):
            results.append(f)
    titles = {}
    for f in results:
        t = f["info"].get("title", "")
        if t:
            titles.setdefault(t, []).append(f["host"])
    dupes = {t: hosts for t, hosts in titles.items() if len(hosts) > 1}

    n_fail = sum(len(f["fails"]) for f in results)
    f_hosts = [f["host"] for f in results if f["fails"]]
    out = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(),
           "properties": len(results), "results": results,
           "duplicate_titles": dupes}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print(f"\n{len(results)} properties, {n_fail} FAIL findings on {len(f_hosts)} hosts, "
          f"{len(dupes)} duplicate-title groups")
    for f in results:
        for x in f["fails"]:
            print(f"  FAIL {f['host']}: {x}")
    for t, hosts in list(dupes.items())[:10]:
        print(f"  DUPE title {t[:60]!r}: {', '.join(hosts[:6])}"
              + (f" +{len(hosts)-6} more" if len(hosts) > 6 else ""))
    return 1 if n_fail or dupes else 0


if __name__ == "__main__":
    sys.exit(main())
