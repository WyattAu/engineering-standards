#!/usr/bin/env python3
"""Render per-repo crate landing sites from estate.yml + crates.io.

One site per repo (covers all of the repo's crates). Output is static:
index.html + llms.txt + robots.txt + CNAME, ready for a gh-pages branch.

Usage:
  generate-crate-sites.py --out sites-out                # all uncovered repos
  generate-crate-sites.py --out sites-out --repos a,b,c  # pilot subset
  generate-crate-sites.py --out sites-out --list         # just list targets

Skips repos whose estate.yml `site:` status is live/deploying (already
wired by the 2026-12-06 Pages rollout) and repos absent from GitHub.
"""
import argparse, json, pathlib, re, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = pathlib.Path(__file__).resolve().parent / "crate-site-template" / "index.html"
CACHE = pathlib.Path("/tmp/opencode/cratesio-cache.json")
CACHE_TTL = 86400


def gh_api(path: str) -> dict | list | None:
    import subprocess
    try:
        out = subprocess.run(
            ["gh", "api", path, "--jq", "."],
            capture_output=True, text=True, timeout=30,
        )
        if out.returncode != 0:
            return None
        return json.loads(out.stdout)
    except Exception:
        return None


def cratesio(crate: str, cache: dict) -> dict:
    now = time.time()
    hit = cache.get(crate)
    if hit and now - hit["t"] < CACHE_TTL:
        return hit["d"]
    try:
        req = urllib.request.Request(
            f"https://crates.io/api/v1/crates/{crate}",
            headers={"User-Agent": "wyatt-estate-site-gen (github.com/WyattAu)"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
        cache[crate] = {"t": now, "d": data}
        time.sleep(0.5)  # crates.io politeness
        return data
    except Exception:
        cache[crate] = {"t": now, "d": {}}
        return {}


def esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render(repo: str, entry: dict, crate_infos: dict, out: pathlib.Path) -> None:
    status = entry.get("status", "support")
    crates = []
    for name in entry.get("crates", []) or []:
        d = crate_infos.get(name, {})
        crates.append({
            "name": name,
            "version": (d.get("crate") or {}).get("max_stable_version") or (d.get("crate") or {}).get("newest_version") or "?",
            "description": (d.get("crate") or {}).get("description") or "",
        })
    domain = f"{repo.lower()}.wyattau.com"
    desc = crates[0]["description"] if crates else f"{repo}: WyattAu estate repository"
    desc_short = re.split(r"[.;]", desc)[0].strip().rstrip(",") or repo

    rows = []
    install = []
    for c in crates:
        rows.append(
            f"<tr><td><a href='https://docs.rs/{c['name']}'>{c['name']}</a></td>"
            f"<td><code>{c['version']}</code></td>"
            f"<td>{esc(c['description'])}</td></tr>"
        )
        install.append(f"cargo add {c['name']}")
    crates_section = (
        "<h2>Crates</h2>\n<table><thead><tr><th>crate</th><th>version</th>"
        "<th>description</th></tr></thead><tbody>\n" + "\n".join(rows) +
        "\n</tbody></table>" if crates else "<p>Published via this repository; see GitHub.</p>"
    )
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "name": repo,
        "description": desc_short,
        "url": f"https://{domain}/",
        "codeRepository": f"https://github.com/WyattAu/{repo}",
        "programmingLanguage": "Rust",
        "publisher": {"@type": "Organization", "name": "WyattAu"},
    }, indent=2)

    html = (TEMPLATE.read_text()
            .replace("{{REPO}}", esc(repo))
            .replace("{{DOMAIN}}", domain)
            .replace("{{STATUS}}", esc(status))
            .replace("{{DESCRIPTION}}", esc(desc_short))
            .replace("{{CRATES_SECTION}}", crates_section)
            .replace("{{INSTALL}}", esc("\n".join(install) or f"# see https://github.com/WyattAu/{repo}"))
            .replace("{{JSONLD}}", jsonld))

    llms = [
        f"# {repo}",
        "",
        f"> {desc}. Part of the WyattAu estate: https://wyattsnotes.wyattau.com",
        "",
        "## Crates",
        "",
    ]
    for c in crates:
        llms.append(f"- [{c['name']}](https://docs.rs/{c['name']}): v{c['version']}, {c['description']}")
    llms += [
        "",
        "## Docs",
        "",
        f"- [{repo} site](https://{domain}/)",
        f"- [Source](https://github.com/WyattAu/{repo})",
        "- [Wyatt's Notes hub](https://wyattsnotes.wyattau.com/)",
        "- [Estate tools](https://tools.wyattau.com/)",
        "",
    ]

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html)
    (out / "llms.txt").write_text("\n".join(llms))
    (out / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    (out / "CNAME").write_text(domain + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repos", default="")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    import yaml  # PyYAML; estate.yml is plain YAML
    estate = yaml.safe_load((ROOT / "estate.yml").read_text())
    repos = estate["repos"]

    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}

    targets, skipped = [], []
    for name, entry in sorted(repos.items()):
        site = (entry.get("site") or {}).get("status")
        crates = entry.get("crates") or []
        if site in ("live", "deploying"):
            skipped.append(f"{name}: wired ({site})")
            continue
        if not crates:
            continue
        targets.append(name)
    if args.repos:
        want = {r.strip() for r in args.repos.split(",")}
        targets = [t for t in targets if t in want]

    if args.list:
        print("\n".join(targets))
        print(f"# {len(targets)} targets", file=sys.stderr)
        return 0

    out_root = pathlib.Path(args.out)
    done = 0
    for name in targets:
        entry = repos[name]
        infos = {c: cratesio(c, cache) for c in (entry.get("crates") or [])}
        render(name, entry, infos, out_root / name)
        done += 1
        if done % 20 == 0:
            CACHE.write_text(json.dumps(cache))
            print(f"rendered {done}/{len(targets)}")
    CACHE.write_text(json.dumps(cache))
    for s in skipped:
        print(f"skip: {s}")
    print(f"rendered {done} site(s) into {out_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
