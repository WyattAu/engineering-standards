#!/usr/bin/env python3
"""site-projections: generate llms.txt + sitemap.xml for the custom
(non-generated-landing) estate sites, from live link discovery.

These sites are bespoke builds (workflows deploy them), so the files
are staged in site-projections/<repo>/ for per-repo integration; the
script also reports where each repo's static source lives when it can
be detected.
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

HOME = pathlib.Path.home()
ES = HOME / "dev/src/github.com/WyattAu/engineering-standards"
STAGE = ES / "site-projections"
UA = {"User-Agent": "wyatt-site-projections"}
SITES = {
    "morph": "https://morph.wyattau.com/",
    "civitforge": "https://civitforge.wyattau.com/",
    "evergreenimageregistry": "https://evergreenimageregistry.wyattau.com/",
    "evergreenshims": "https://evergreenshims.wyattau.com/",
    "runnerimages": "https://runnerimages.wyattau.com/",
    "aileron": "https://aileron.wyattau.com/",
    "engineering-standards": "https://engineering-standards.wyattau.com/",
    "ldir": "https://ldir.wyattau.com/",
    "poolkit": "https://poolkit.wyattau.com/",
    "shroom-theme": "https://shroom-theme.wyattau.com/",
}


def fetch(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()[:200000].decode("utf-8", "replace"), r.headers
    except Exception:
        return 0, "", None


def discover(base):
    """Fetch homepage, collect same-host page URLs (1 hop)."""
    st, body, _ = fetch(base)
    if st != 200:
        return base, [], f"homepage {st}"
    m = re.search(r"<title>([^<]{0,140})", body)
    title = m.group(1).strip() if m else base
    links = set()
    for href in re.findall(r'href="([^"#?]+)"', body):
        if href.startswith("/") and not href.startswith("//"):
            links = links | {base.rstrip("/") + href}
        elif href.startswith(base):
            links = links | {href}
    pages = [base]
    for u in sorted(links):
        if u == base or u.endswith((".css", ".js", ".png", ".jpg", ".svg", ".ico", ".xml", ".txt", ".json", ".woff2")):
            continue
        st2, b2, h2 = fetch(u)
        if st2 == 200 and ("text/html" in (h2.get("Content-Type", "") if h2 else "")):
            pages.append(u)
        if len(pages) >= 60:
            break
    return title, pages, None


def llms_txt(name, title, pages):
    lines = [f"# {name}", "", f"> {title}", "",
             "## Pages", ""]
    for u in pages:
        path = u.split("//", 1)[1].split("/", 1)
        label = path[1] if len(path) > 1 and path[1] else "home"
        lines.append(f"- [{label}]({u})")
    lines += ["", f"Part of the WyattAu estate: https://wyattsnotes.wyattau.com", ""]
    return "\n".join(lines)


def sitemap_xml(pages, today):
    items = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in pages)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{items}\n</urlset>\n")


def main():
    today = dt.date.today().isoformat()
    STAGE.mkdir(exist_ok=True)
    report = {}
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        for name, (title, pages, err) in ex.map(lambda x: (x[0], discover(x[1])), SITES.items()):
            report[name] = {"title": title, "pages": len(pages), "error": err}
            if err and not pages:
                continue
            out = STAGE / name
            out.mkdir(parents=True, exist_ok=True)
            (out / "llms.txt").write_text(llms_txt(name, title, pages))
            (out / "sitemap.xml").write_text(sitemap_xml(pages, today))
    for name, r in report.items():
        print(f"{name}: {r['pages']} pages, title={r['title'][:50]!r}" + (f" ERR={r['error']}" if r["error"] else ""))
    print(f"staged in {STAGE}")


if __name__ == "__main__":
    main()
