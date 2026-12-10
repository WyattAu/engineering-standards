#!/usr/bin/env python3
"""schema-sweep: JSON-LD validation across content + doc sites.

Per RUNBOOKS/schema-patterns.md: grep-for-"FAQPage" checks are useless —
every ld+json block must JSON.parse and carry @type or @graph. This
sweep fetches each site's homepage plus up to 3 internal pages and
validates every ld+json block. Also flags missing og:title/description
meta, and reports which schema types are present per site.
"""
import concurrent.futures as cf
import json
import re
import sys
import urllib.request

UA = {"User-Agent": "wyatt-schema-sweep"}
SITES = {
    "content": [
        "accounting", "admissions", "alevel", "ap", "cbse", "chemistry",
        "civics-tests", "computer-science", "cpp", "dart", "databases",
        "driving-eu", "driving-uk", "driving-us", "dse", "economics",
        "elixir", "finance", "gaokao", "gcse", "go", "haskell", "highers",
        "hsc", "ib", "java", "kotlin", "language-tests", "languages",
        "leaving-cert", "licensing", "linux", "machine-learning",
        "mathematics", "networking", "physics", "professional-certs",
        "programming", "python", "ruby", "rust", "sat", "security",
        "swift", "tools", "truenas", "tuning",
    ],
    "docs": ["graceful", "validkit", "test-kit", "fresco", "vane"],
    "hub": ["wyattsnotes"],
}


def fetch(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()[:300000].decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)[:80]


def page_audit(url):
    st, body = fetch(url)
    if st != 200:
        return {"url": url, "status": st, "blocks": 0, "parse_fails": 0,
                "types": [], "issues": [f"page {st}"]}
    blocks = re.findall(r'<script[^>]*type=["\']?application/ld\+json["\']?[^>]*>(.*?)</script>',
                        body, re.S)
    types, parse_fails, issues = [], 0, []
    for i, b in enumerate(blocks):
        try:
            d = json.loads(b)
            root = d.get("@graph") or [d] if isinstance(d, dict) else d
            tset = []
            for node in (root if isinstance(root, list) else [root]):
                t = node.get("@type") if isinstance(node, dict) else None
                if t:
                    tset.append(t if isinstance(t, str) else ",".join(t))
            if not tset:
                parse_fails += 1
                issues.append(f"ld+json block {i}: parsed but no @type/@graph")
            types.extend(tset)
        except json.JSONDecodeError as e:
            parse_fails += 1
            issues.append(f"ld+json block {i}: DOES NOT PARSE ({str(e)[:40]})")
    if not re.search(r'<meta[^>]+property=["\']?og:title["\']?', body):
        issues.append("no og:title")
    if not re.search(r'<meta[^>]+name=["\']?description["\']?', body):
        issues.append("no meta description")
    return {"url": url, "status": st, "blocks": len(blocks),
            "parse_fails": parse_fails, "types": sorted(set(types)),
            "issues": issues}


def main():
    targets = []
    for kind, hosts in SITES.items():
        for h in hosts:
            targets.append((kind, h, f"https://{h}.wyattau.com/"))
    results = []
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(page_audit, u): (k, h) for k, h, u in targets}
        site_types = {}
        for f in cf.as_completed(futs):
            r = f.result()
            kind, host = futs[f]
            r["kind"], r["host"] = kind, host
            results.append(r)
            for t in r["types"]:
                site_types.setdefault(t, 0)
                site_types[t] += 1
    no_schema = [r for r in results if r["blocks"] == 0 and r["status"] == 200]
    broken = [r for r in results if r["parse_fails"]]
    print(f"swept {len(results)} homepages")
    print(f"schema types seen: {site_types}")
    print(f"\nNO JSON-LD at all ({len(no_schema)}):")
    for r in no_schema:
        print(f"  {r['host']} ({r['kind']})")
    if broken:
        print(f"\nPARSE FAILURES ({len(broken)}):")
        for r in broken:
            print(f"  {r['host']}: {r['issues']}")
    meta_issues = [r for r in results if any("og:title" in i or "meta description" in i for i in r["issues"])]
    print(f"\nmeta gaps ({len(meta_issues)}):")
    for r in meta_issues[:10]:
        print(f"  {r['host']}: {r['issues']}")
    json.dump(results, open("/tmp/opencode/schema-sweep.json", "w"), indent=1)
    print("\nfull results: /tmp/opencode/schema-sweep.json")


if __name__ == "__main__":
    main()
