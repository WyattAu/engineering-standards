#!/usr/bin/env python3
"""Estate audit — the single source of truth for WyattAu repo/crate health.

`estate.yml` is the manifest of record: one entry per repo, with its area,
status, and the crates.io packages it publishes. This script proves the
manifest still matches reality on three axes, and reports the two classes of
drift that silently rot an estate of this size:

  1. **Pin drift** — a crate pinned by exact version in a consumer repo
     (`estate-integration/Cargo.toml`) no longer matches the version
     published on crates.io. The consumer tests an artifact nobody ships.
  2. **Coverage debt** — a published crate is never composed by any
     consumer suite, so nothing proves it still works with its neighbours.

It also measures **adoption** (INFO-class telemetry, non-blocking): which
repos in the local dev tree actually depend on each published crate, read
from their Cargo.lock name tables. M-5/M-6 budget numbers assume "adoption
arrives as consumers adopt"; this section is what makes that claim
measurable instead of assumed.

Usage:
    estate-audit.py                  # audit, human-readable report, exit 1 on errors
    estate-audit.py --json           # machine-readable findings
    estate-audit.py --sync           # refresh the *_seen metadata fields in estate.yml
    estate-audit.py --offline        # skip network (uses the last cached snapshot)

Exit codes:
    0  no errors (warnings allowed)
    1  manifest errors (missing repo, unpinned core crate, unowned crate)
    2  bad invocation / missing dependencies

Manifest schema (see ../estate.yml):
    repos.<name>.area      one of AREAS
    repos.<name>.status    one of STATUSES
    repos.<name>.crates    crates.io package names published from this repo
    repos.<name>.canonical_of  repo names this one supersedes
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os

import datafmt  # estate.data v1 envelope (same scripts/ directory)
import pathlib
import re
import subprocess
import time
import sys
import urllib.error
import urllib.request

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("estate-audit.py needs PyYAML: pip install pyyaml")

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "estate.yml"
CACHE = ROOT / ".estate-cache.json"
OWNER = "WyattAu"
# crates.io numeric owner id for the WyattAu account (from /api/v1/users/WyattAu)
CRATES_OWNER_ID = "404181"
# Repos that consume estate crates, and where to read them from. `owner/repo`
# reads the default branch; `owner/repo@ref` reads that ref.
#
# These are the repos the "composed by a consumer" claim is made against, so
# this list is the audit's *entitlement* (engineering-standards AGENTS.md
# rule 7: a gate must prove it is entitled to the claim it makes). A crate
# consumed by a product repo that is not listed here is reported as uncomposed
# even though it is not. `estate-integration` is the test suite and pins
# exactly, which is what makes the drift check meaningful; product repos pin
# caret ranges, which counts as consumption but not as a pin.
CONSUMERS = (
    "WyattAu/estate-integration",
    # The PDF editor. Main carries the full platform composition: exact-pins
    # chisel-audit 0.2.0, chisel-assets 0.1.0, chisel-kernel 0.1.0 and
    # script-gate-kit 0.1.0 (the durable document trail, the fuzz-converged
    # refuse gate, and the platform settings surface — local-only vs team
    # library), dogfoods theme-kit/color-kit (5c9e7fac), and the app's Chisel
    # layer records every open and save into the CAS + the tamper-evident
    # trail.
    "WyattAu/chisel-doc",
    # The composition suite's second crate: a separate manifest with its own
    # lockfile, because its signalkit/skillkit/trendkit pins need rusqlite 0.40
    # while the root's eventbus-kit needs 0.32 and rusqlite links native
    # sqlite3, so the two majors cannot share one graph. The suites in that
    # directory are real coverage; without this entry the audit would report
    # nine crates as uncomposed that are in fact composed one directory over.
    "WyattAu/estate-integration@HEAD sqlite-side",
    # SkyGauge: the satellite alt-data product (private). Consumes fetch-kit
    # 0.2 (caret) for the CDSE catalog search and EIA dnav series fetches —
    # both intermittently flaky public endpoints where retry+backoff is the
    # fix; the P2 pipeline example and sg-ingest::cdse::search are the call
    # sites. Consumption recorded 2026-11-14.
    "WyattAu/skygauge",
    # opphub: the opportunities aggregator. Consumes estate-data-kit
    # 0.1.0 (opphub-core::envelope is a thin adapter over it: loud-loss
    # mapping, caller stamps) and estate-data-derive 0.1.0
    # (StorePayload derive, kind "opphub.opportunities"). Recorded
    # 2026-12-24.
    "WyattAu/opphub",
)

UA = "wyatt-estate-audit (+https://github.com/WyattAu/engineering-standards)"
NET_TIMEOUT = 30

REPO_KEYS = {"area", "status", "notes", "crates", "crates_planned", "canonical_of",
             "fork", "gated",
             "_seen",
             "docs",
             "site"}

# ADR-0037: a foreign-owned crates.io name under a `crates_planned:`
# reservation fails the gate. Graduated from advisory `debt` to `error`
# at Round 46's opening (2026-12-16), after the check ran the full
# Round 45 advisory cycle with zero findings across eight online
# reservation verifications. This constant is the gate's severity; do
# not lower it without an ADR.
NAMESPACE_KIND = "error"

AREAS = {
    "infra",  # CI, templates, dotfiles, infra stacks, images
    "auth",   # credentials, identity, authorization
    "net",    # transports, proxies, gateways, wire codecs
    "obsv",   # telemetry, metrics, health, logging
    "money",  # money, ledger, billing, spreadsheets, reporting
    "data",   # storage, encoding, encoding/decoding, search
    "conc",   # concurrency, actors, pools, IPC
    "ui",     # leptos / charting / theming / design system
    "dx",     # dev tooling, testing, CI, templates
    "docs",   # documentation pipeline, publishing
    "app",    # applications and products
    "research",  # experiments, engines, models
    "personal",  # private personal repos
}

STATUSES = {
    "core",      # published + dogfooded in a consumer suite
    "client",    # upstream-owned client work, tracked for inventory only (ADR-0043)
    "support",   # published, active, not yet composed
    "orphan",    # published, no dogfood coverage, no recent activity
    "dormant",   # no meaningful activity for a long window
    "template",  # scaffolding for other repos
    "fork",      # upstream fork kept for vendoring/patching
    "personal",  # private, not part of the published estate
    "infra",     # CI/infra/tooling, not a published crate
}

# Published crates orphaned by deleted repositories: the publishing repo is
# gone upstream, so no manifest entry can claim them. Candidates for yank or
# ownership transfer; recorded so the audit reports intent, not an error.
# Repos intentionally absent from GitHub (private Forgejo, or local-only
# with no remote). The missing-repo check downgrades these to info (the
# manifest entry is the source of truth; see the entry's notes for the
# reason). Client-work class added by ADR-0043.
FORGEJO_ONLY = {
    "reggap": "lives on the private Forgejo, not GitHub (see estate.yml notes)",
    "Ayos": "QuestHive client work on the private Forgejo (ADR-0043)",
    "BlocMarket_app": "BlocMarket client work on the private Forgejo (ADR-0043)",
    "FlutterFolio": "client work on the private Forgejo (ADR-0043)",
    "QuestHive": "QuestHive client work on the private Forgejo (ADR-0043)",
    "aether-enterprise": "Aether client work on the private Forgejo (ADR-0043)",
    "elo-app-beta": "joshkad client work on the private Forgejo (ADR-0043)",
    "estate-marketing": "estate marketing, private Forgejo (ADR-0043)",
    "estate-telegram": "estate Telegram ops, private Forgejo (ADR-0043)",
    "estate-watch": "estate watch ops, private Forgejo (ADR-0043)",
    "keel-schedules": "keel schedules app, private Forgejo (ADR-0043)",
    "kilnplatform-site": "Kilnplatform site, private Forgejo (ADR-0043)",
    "loops": "loops app, private Forgejo (ADR-0043)",
    "market-intel": "market intel, private Forgejo (ADR-0043)",
    "quest-hive-app": "QuestHive client work on the private Forgejo (ADR-0043)",
    "rankhub_app": "Rankhub client work on the private Forgejo (ADR-0043)",
    "suture-enterprise": "suture client work on the private Forgejo (ADR-0043)",
    "streamformer-mcp": "estate MCP server, private Forgejo (ADR-0043)",
    "fetchkit": "on GitHub (verified via repo view; renamed fetch-kit lineage) but omitted from gh repo list output (ADR-0043)",
    "kiln": "commerce kernel, on GitHub but omitted from gh repo list output (ADR-0043)",
    "ebayphone": "local-only, no published remote (ADR-0043)",
    "estate-spread-audit": "local-only, no published remote (ADR-0043)",
    "rmcp-wasm": "local-only wasm port fork, no remote (ADR-0043)",
    "sqlx-core-wasm": "local-only wasm port fork, no remote (ADR-0043)",
    "sqlx-macros-core-wasm": "local-only wasm port fork, no remote (ADR-0043)",
    "src": "local-only scratch, no remote (ADR-0043)",
    "tachyon-plugins": "local-only plugin experiments, no remote (ADR-0043)",
    "tokio-wasm": "local-only wasm port fork, no remote (ADR-0043)",
}

UNCLAIMED_EXEMPT = {
    "omni-md": "publishing repo deleted; omni markdown tools pending yank-or-transfer decision",
    "omni-md-server": "publishing repo deleted; omni markdown tools pending yank-or-transfer decision",
    "omni-tick": "publishing repo deleted; omni markdown tools pending yank-or-transfer decision",
}

# GitHub repos intentionally absent from estate.yml (retired, probe-only,
# or otherwise not estate inventory). The reverse missing-from-manifest
# check downgrades these to info: the audit reports intent, not an error.
EXCLUDED = {
    "tmp-push-probe": "archived 2026-11-14; push-pipeline probe served its purpose; removed from manifest (ADR-0043 rollout)",
    "apps": "opaque scratch dir in the dev tree; no commits, no origin (ADR-0043 sweep 2026-12-26)",
    "docs": "scratch docs dir in the dev tree root; no commits, no origin (ADR-0043 sweep 2026-12-26)",
    "src": "stray src dir in the dev tree root; no commits, no origin (ADR-0043 sweep 2026-12-26)",
    "control-plane": "empty control-plane dir in the dev tree; no commits, no origin (ADR-0043 sweep 2026-12-26)",
    "web-astro": "empty web-astro dir in the dev tree; no commits, no origin (ADR-0043 sweep 2026-12-26)",
}

# Published crates that are never dogfooded by design, with the reason. Keeps
# the coverage report honest instead of shouting about every lepto.
COVERAGE_EXEMPT = {
    "leptos-*": "UI components; exercised by crdt-demo / site, not by the API suites",
    "vane-*": "separate product monorepo with its own test suite",
    "polyfont-*": "editor plugin family, dormant since 2026-05",
    "suture-*": "separate product monorepo, under evaluation (see estate.yml notes)",
    "reggap": "lives on the private Forgejo, not GitHub (see estate.yml notes)",
    "crawlkit-*": "separate product monorepo with its own test suite",
    "ply*": "charting library, wasm-first",
    "resilient-fetch": "superseded by fetch-kit; kept pinned for the migration round",
    "loop-retry": "repo retry-backoff; renamed package, same crate",
    "typed-id-new": "placeholder crate name (0.0.0, README: 'typed-id-new was a placeholder name'); the derive crate typed-id-derive is composed directly by estate-integration",
    "fresco-*": "separate product monorepo with its own test suite",
    "accounting-api": "standalone product app (repo ledger-api) with its own HTTP suite; estate-integration composition is a later-round candidate",
    # The skillkit and trendkit facade crates are CLIs with no lib target, so
    # no consumer can pin them: a dependency on a lib-less crate does not
    # resolve. Their library surface (skillkit-core/-store, trendkit-core/
    # -profile) is exact-pinned and exercised by tests/token_routing.rs, and
    # the facades themselves are exercised by their own repos' CI. Recorded
    # 2026-10-21 when the coverage ledger was driven to zero otherwise.
    "skillkit": "CLI facade, no lib target; its library members are pinned directly (skillkit-core, skillkit-store)",
    "bizkit": "CLI facade, no lib target; bizkit-core is composed by the sqlite-side graph's EDGAR suite (estate-integration)",
    "bizkit-core": "composed by the sqlite-side graph (tests/bizkit_edgar.rs), which the CONSUMERS audit reads as estate-integration@HEAD:sqlite-side",
    "trendkit": "CLI facade, no lib target; its library members are pinned directly (trendkit-core, trendkit-profile)",
    # The 2026-11-09 kits wave (parallel session): published 0.1.0s without
    # consumer suites yet. Exempted pending composition — tracked in the SIS
    # loop backlog (iteration 25). Recorded 2026-11-14.
    "alertkit": "kits wave 2026-11-09; composition suite pending (SIS loop)",
    "feedkit": "kits wave 2026-11-09; composition suite pending (SIS loop)",
    "graphkit": "kits wave 2026-11-09; composition suite pending (SIS loop)",
    "marketdata-kit": "kits wave 2026-11-09; composition suite pending (SIS loop)",
    "ontokit": "kits wave 2026-11-09; composition suite pending (SIS loop)",
    # os-core (sovereign OS experiment, 2026-11-08): allocator crates with
    # no_std/no-alloc targets that the API suites cannot host.
    "omni-cap": "os-core allocator (no_std target); composition pending",
    "omni-heap": "os-core allocator (no_std target); composition pending",
    "omni-ring": "os-core allocator (no_std target); composition pending",
}

DORMANT_DAYS = 120  # no push for this long = dormant, unless pinned as core

# --- adoption telemetry -----------------------------------------------------
# A crate published more than this many days ago with zero consumers anywhere
# in the dev tree is DEBT (the "one implementation, many consumers" doctrine:
# a crate nobody composes is a second implementation waiting to happen).
# Newer crates get the benefit of the doubt; adoption gaps are otherwise
# INFO-class and never block the gate.
ADOPTION_DEBT_DAYS = 30

# Local checkout root of the estate. The audit's consumer-pin checks read
# GitHub (the entitlement question); adoption reads the dev tree (the
# reality question). Override with ESTATE_DEV_ROOT on machines that keep
# checkouts elsewhere.
DEV_ROOT = pathlib.Path(
    os.environ.get("ESTATE_DEV_ROOT",
                   pathlib.Path.home() / "dev/src/github.com" / OWNER))


def load_tiers() -> tuple[dict[str, str], list[str]]:
    """crate -> L0..L3 from scripts/estate-tiers.json.

    Entries found outside the `tiers` table (hand-edit drift: the file is
    regenerated as one table, so top-level scalars mean someone appended at
    the wrong nesting level) are merged for lookup AND returned, so the
    audit reports the drift instead of silently honouring it.
    """
    path = ROOT / "scripts" / "estate-tiers.json"
    if not path.exists():
        return {}, []
    raw = json.loads(path.read_text())
    tiers = dict(raw.get("tiers") or {})
    strays = sorted(
        k for k, v in raw.items()
        if k not in ("_comment", "tiers") and isinstance(v, str)
    )
    for k in strays:
        tiers.setdefault(k, raw[k])
    return tiers, strays


def scan_dev_tree(dev_root: pathlib.Path) -> dict[str, dict[str, list[str]]]:
    """crate consumption table built from the dev tree's Cargo.locks.

    The lockfile name-table is the truth for "actually depended": cargo only
    records a package it resolved into the build graph, with the version it
    resolved to. Workspace members and path-only deps appear there too, so
    the publishing repo is excluded downstream; a registry dependency in any
    OTHER repo's lockfile is adoption evidence.

    Scan depth is bounded at two levels (`repo/Cargo.lock` plus one subdir
    level, the sqlite-side / fuzz pattern the pin check already models).
    Deeper lockfiles are test fixtures and example sandboxes; they would
    inflate consumer counts without being adoption.
    """
    out: dict[str, dict[str, list[str]]] = {}
    if not dev_root.is_dir():
        return out
    import tomllib

    locks = sorted(dev_root.glob("*/Cargo.lock"))
    locks += sorted(dev_root.glob("*/*/Cargo.lock"))
    for lock in locks:
        rel = lock.relative_to(dev_root)
        try:
            data = tomllib.loads(lock.read_text())
        except (tomllib.TOMLDecodeError, OSError, UnicodeDecodeError) as exc:
            print(f"warn: could not parse {rel}: {exc}", file=sys.stderr)
            continue
        table = out.setdefault(rel.parts[0], {})
        for pkg in data.get("package", []):
            name, ver = pkg.get("name"), pkg.get("version")
            if name and ver and ver not in table.setdefault(name, []):
                table[name].append(ver)
    return out


def adoption(man: Manifest, crates: dict, dev_tree: dict,
             tiers: dict) -> dict | None:
    """Per published crate: who actually depends on it, and at what version.

    Returns None-shaped data only when the dev tree itself is missing (the
    caller guards), because a missing tree must not read as "zero
    adoption": absence of evidence from a tree that was never scanned is
    the same lie as loop 25's invisible private repos.
    """
    declared: dict[str, str] = {}
    for repo, entry in man.repos.items():
        for crate in entry.get("crates", []) or []:
            declared[crate] = repo

    today = dt.date.today()
    rows: list[dict] = []
    debt: list[dict] = []
    for crate, repo in sorted(declared.items()):
        if crate not in crates:
            continue  # unpublished: already an error in the manifest check
        consumers = sorted(
            r for r, table in dev_tree.items()
            if r != repo and crate in table
        )
        versions = sorted({v for r in consumers for v in dev_tree[r][crate]})
        row = {"crate": crate, "tier": tiers.get(crate, "-"), "repo": repo,
               "consumers": consumers, "versions": versions}
        rows.append(row)
        if not consumers:
            reason = exempt(crate)
            if reason:
                row["exempt"] = reason
                continue
            published = (crates[crate].get("created")
                         or crates[crate].get("updated") or "")
            if published:
                age = (today - dt.date.fromisoformat(published)).days
                row["published"] = published
                row["age_days"] = age
                if age > ADOPTION_DEBT_DAYS:
                    row["debt"] = True
                    debt.append(row)
    adopted = sum(1 for r in rows if r["consumers"])
    # Discoverability inventory (survey 2026-12-04: graceful publishes
    # shutdown-kit, ratelimit publishes throttle-kit - consumers
    # grepping by repo name miss both). A pair is a mismatch only when
    # NOTHING connects them: no shared hyphen/underscore token (the
    # algo-kit -> algo-* family convention reads as one family) and no
    # common prefix of 4+ chars (cachekit -> cache-pal reads as one
    # family). INFO telemetry; the fix is docs and the repo-to-crate
    # map, not renames.
    def _connected(repo: str, crate: str) -> bool:
        repo_l, crate_l = repo.lower(), crate.lower()
        if crate_l in repo_l or repo_l in crate_l:
            return True
        repo_tokens = {t for t in repo_l.replace("-", "_").split("_") if t}
        crate_tokens = {t for t in crate_l.replace("-", "_").split("_") if t}
        if repo_tokens & crate_tokens:
            return True
        lcp = 0
        for a, b in zip(repo_l, crate_l):
            if a != b:
                break
            lcp += 1
        return lcp >= 4

    mismatches = sorted(
        (repo, crate) for crate, repo in declared.items()
        if crate in crates and not _connected(repo, crate)
    )
    return {
        "dev_root": str(DEV_ROOT),
        "repos_scanned": len(dev_tree),
        "published": len(rows),
        "adopted": adopted,
        "ratio": round(adopted / len(rows), 3) if rows else 0.0,
        "crates": rows,
        "debt": debt,
        "mismatches": mismatches,
    }


# --------------------------------------------------------------------------
# network
# --------------------------------------------------------------------------

def _get_json(url: str, retries: int = 3) -> dict | list:
    """GET with 429/5xx retry — crates.io rate-limits bursts, and an
    unhandled 429 read as 'crate not found' produces false
    'manifest claims a crate that is not published' errors."""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=NET_TIMEOUT) as fh:
                return json.loads(fh.read())
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise  # a genuine miss is data, not a transport failure
            last = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"GET {url} failed after {retries} attempts: {last}")


def fetch_repos() -> list[dict]:
    raw = subprocess.run(
        ["gh", "repo", "list", OWNER, "--limit", "1000", "--json",
         "name,description,isArchived,isFork,pushedAt,visibility,primaryLanguage"],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(raw)


def token_sees_private_repos() -> bool:
    """Can this token see other private repos? Positive proof or False.

    A GITHUB_TOKEN is an installation token: it sees only the current repo, so
    every private repo in the manifest looks deleted. A PAT sees them. The
    probe is `GET /user`, which installation tokens cannot call and user
    tokens can. Without this, CI invents 14 phantom "repo does not return"
    errors (loop 25) and a six-day red gate nobody could trust.
    """
    result = subprocess.run(
        ["gh", "api", "user", "--jq", ".login"],
        capture_output=True, text=True,
    )
    # Positive proof only. Anything else -- installation token, missing
    # credentials, an unfamiliar error -- means we cannot see private repos,
    # so we must not claim a manifest repo is gone. Loop 25 shipped the
    # stricter half of this rule, but a step without GH_TOKEN in its env
    # still fell back to asserting absence it had not earned.
    return bool(result.returncode == 0 and result.stdout.strip())


def fetch_crates() -> dict:
    """Every package published under the WyattAu crates.io account."""
    out: dict[str, dict] = {}
    page = 1
    while True:
        data = _get_json(
            f"https://crates.io/api/v1/crates?user_id={CRATES_OWNER_ID}&per_page=100&page={page}"
        )
        crates = data.get("crates") or []
        for c in crates:
            out[c["name"]] = {
                "max_stable": c.get("max_stable_version"),
                "updated": (c.get("updated_at") or "")[:10],
                # First-publish date. Adoption debt ages on this, not
                # updated_at: a republish would otherwise reset the clock
                # on a crate that has never had a consumer.
                "created": (c.get("created_at") or "")[:10],
                "downloads": c.get("downloads", 0),
            }
        if len(crates) < 100:
            return out
        page += 1


def split_consumer(spec: str) -> tuple[str, str, str]:
    """Split a consumer spec into (repo, ref, manifest path).

    `owner/repo`            -> (owner/repo, HEAD, Cargo.toml)
    `owner/repo@ref`        -> (owner/repo, ref, Cargo.toml)
    `owner/repo@ref subdir` -> (owner/repo, ref, subdir/Cargo.toml)
    """
    path = "Cargo.toml"
    spec = spec.strip()
    if " " in spec:
        spec, path = spec.rsplit(" ", 1)
        path = f"{path}/Cargo.toml"
    if "@" in spec:
        repo, ref = spec.rsplit("@", 1)
        return repo, ref, path
    return spec, "HEAD", path


def fetch_consumer_pins(repo_spec: str) -> tuple[dict[str, str], dict[str, str]]:
    """Read a consumer's manifest.

    Returns `(exact, loose)`:
      * `exact`  crate -> version, for `=1.2.3` specs only. These are the pins
        the drift check is entitled to reason about.
      * `loose`  crate -> version, for every version spec including caret
        ranges. These count as consumption.

    The split matters because the two questions were previously conflated: a
    product pinning `theme-kit = "0.1.0"` consumes it, and reporting that as
    "never composed" is a false claim. But a caret range is not a pin, so it
    must not produce a drift finding.

    `[workspace.dependencies]` is read alongside the root sections. A
    workspace that declares `theme-kit = { workspace = true }` in its member
    crates keeps the version in the workspace table, so reading only the root
    sections would miss every pin in such a repo.
    """
    repo, ref, manifest_path = split_consumer(repo_spec)
    try:
        raw = subprocess.run(
            ["gh", "api", f"repos/{repo}/contents/{manifest_path}?ref={ref}"],
            capture_output=True, text=True, check=True,
        ).stdout
    except subprocess.CalledProcessError:
        print(f"warn: could not read {repo_spec}/{manifest_path}", file=sys.stderr)
        return {}, {}
    import base64
    import tomllib

    text = base64.b64decode(json.loads(raw)["content"]).decode()
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        print(f"warn: could not parse {repo}/{manifest_path}: {exc}", file=sys.stderr)
        return {}, {}

    sections = [
        data.get("dependencies"),
        data.get("dev-dependencies"),
        data.get("build-dependencies"),
        (data.get("workspace") or {}).get("dependencies"),
    ]
    exact: dict[str, str] = {}
    loose: dict[str, str] = {}
    for section in sections:
        for name, spec in (section or {}).items():
            if isinstance(spec, str):
                ver, real = spec, name
            elif isinstance(spec, dict):
                # `pkg = { workspace = true }`: the member names the crate but
                # carries no version, because the real one lives in
                # `[workspace.dependencies]` (read above). That is still
                # consumption, so the crate must be counted or a member-only
                # consumer reads as absent.
                if spec.get("workspace") is True and not spec.get("version"):
                    real = spec.get("package", name)
                    loose.setdefault(real, "*")
                    continue
                # `pkg = { package = "other", version = "=1.2.3" }` renames.
                ver, real = spec.get("version"), spec.get("package", name)
            else:
                continue
            if not isinstance(ver, str):
                continue
            loose[real] = ver
            if ver.startswith("="):
                exact[real] = ver[1:]
    return exact, loose


CACHE_KIND = "engineering-standards.audit-cache"


def load_cache() -> dict:
    # estate.data v1 (AGENTS.md mandate): the audit cache is durable
    # runtime state, so it goes through the envelope with kind
    # validation. A cache written before the mandate (bare payload) is
    # accepted by the legacy fallback and re-wrapped on the next save.
    return datafmt.load(str(CACHE), CACHE_KIND, default={})


def save_cache(data: dict) -> None:
    datafmt.save(str(CACHE), CACHE_KIND, data)


# --------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------

class Manifest:
    def __init__(self, path: pathlib.Path):
        # strict duplicate-key check first: safe_load silently lets the
        # LAST duplicate key win, which has twice shadowed fresh registry
        # data (sat-kit 2026-12-04, keymoat 2026-12-09).
        lint = ROOT / "scripts" / "estate-yaml-lint.py"
        if lint.exists():
            import subprocess
            r = subprocess.run([sys.executable, str(lint), str(path)],
                               capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                raise ValueError(f"estate.yml lint failed: {r.stderr.strip()}")
        raw = yaml.safe_load(path.read_text())
        self.schema = raw.get("schema", 1)
        self.repos: dict[str, dict] = raw["repos"]
        self.pins_held: list[dict] = raw.get("pins_held") or []
        self.path = path

    def problems(self) -> list[str]:
        out = []
        for name, entry in sorted(self.repos.items()):
            if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
                out.append(f"{name}: illegal repo name")
            area = entry.get("area")
            if area not in AREAS:
                out.append(f"{name}: area {area!r} not in {sorted(AREAS)}")
            status = entry.get("status")
            if status not in STATUSES:
                out.append(f"{name}: status {status!r} not in {sorted(STATUSES)}")
            if not entry.get("area") or not entry.get("status"):
                out.append(f"{name}: needs both area and status")
            for sup in entry.get("canonical_of", []) or []:
                if sup not in self.repos:
                    out.append(f"{name}: canonical_of {sup!r} is not a known repo")
                elif sup == name:
                    out.append(f"{name}: canonical_of itself")
            for dep in entry.get("consumes", []) or []:
                if dep not in self.repos:
                    out.append(f"{name}: consumes {dep!r} is not a known repo")
            for key in sorted(entry):
                if key not in REPO_KEYS:
                    out.append(f"{name}: unknown key {key!r} (typo?)")
            docs = entry.get("docs")
            if docs is not None:
                DOCS_KEYS = {"tier", "specs", "truth_table", "llms_txt",
                             "status", "last_audit", "notes"}
                if not isinstance(docs, dict):
                    out.append(f"{name}: docs block must be a mapping")
                else:
                    for dkey in sorted(docs):
                        if dkey not in DOCS_KEYS:
                            out.append(f"{name}: unknown docs key {dkey!r} (typo?)")
                    if docs.get("tier") not in {"s", "k", "a", "d"}:
                        out.append(f"{name}: docs tier {docs.get('tier')!r} not in s/k/a/d")
                    if docs.get("status") not in {"current", "draft", "frozen", "stale", "superseded"}:
                        out.append(f"{name}: docs status {docs.get('status')!r} invalid")
                    la = docs.get("last_audit")
                    if not (isinstance(la, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", la)):
                        out.append(f"{name}: docs last_audit {la!r} not an ISO date")
                    if not isinstance(docs.get("specs", []), list):
                        out.append(f"{name}: docs specs must be a list of paths")
                    if not isinstance(docs.get("llms_txt", False), bool):
                        out.append(f"{name}: docs llms_txt must be a bool")
            site = entry.get("site")
            if site is not None:
                SITE_KEYS = {"url", "status"}
                if not isinstance(site, dict):
                    out.append(f"{name}: site block must be a mapping")
                else:
                    for skey in sorted(site):
                        if skey not in SITE_KEYS:
                            out.append(f"{name}: unknown site key {skey!r} (typo?)")
                    url = site.get("url")
                    if not (isinstance(url, str) and url.startswith("https://")):
                        out.append(f"{name}: site url {url!r} must be an https URL")
                    if site.get("status") not in {"live", "deploying", "planned", "dead"}:
                        out.append(f"{name}: site status {site.get('status')!r} "
                                   "not in live/deploying/planned/dead")
                    if site.get("status") == "live" and not isinstance(url, str):
                        out.append(f"{name}: site status live requires a url")
        return out

    def pin_problems(self) -> list[str]:
        out = []
        seen = set()
        for hold in self.pins_held:
            key = (hold.get("consumer"), hold.get("crate"))
            if key in seen:
                out.append(f"duplicate hold for {key}")
            seen.add(key)
            if not hold.get("reason"):
                out.append(f"hold on {key} has no reason")
            if hold.get("consumer") not in CONSUMERS:
                out.append(f"hold names an unknown consumer {hold.get('consumer')!r}")
        return out

    def dump(self) -> str:
        return self.path.read_text()


# --------------------------------------------------------------------------
# audit
# --------------------------------------------------------------------------

def exempt(crate: str) -> str | None:
    for pattern, reason in COVERAGE_EXEMPT.items():
        if fnmatch(crate, pattern):
            return reason
    return None


def make_namespace_resolver(crates: dict):
    """ADR-0037: classify a not-published-here name against crates.io.

    "owned" never reaches the network (membership in the account's
    published set is checked first); this classifies the rest. Network
    trouble yields "unknown", never a punishment — the same leniency the
    pin-drift check applies, and for the same reason: a gate must not
    lie about a name because a request timed out.
    """
    def resolve(name: str) -> str:
        try:
            _get_json(f"https://crates.io/api/v1/crates/{name}")
            return "foreign"
        except urllib.error.HTTPError as exc:
            return "free" if exc.code == 404 else "unknown"
        except Exception:
            return "unknown"
    return resolve


def namespace_findings(planned: dict[str, str], declared: dict[str, str],
                       crates: dict, resolve) -> list[dict]:
    """ADR-0037: verify reserved names against crates.io ownership.

    planned:  crate -> repo reserving it (manifest `crates_planned:`)
    declared: crate -> repo publishing it (manifest `crates:`)
    crates:   packages published under the account (name -> info)
    resolve:  name -> "free" | "foreign" | "unknown" for non-account names

    Pure function of its arguments; the self-test drives it with fake
    resolvers and needs no network.
    """
    findings: list[dict] = []
    for crate, repo in sorted(planned.items()):
        if crate in declared:
            findings.append({"kind": "error", "subject": crate,
                "message": f"reserved by {repo} but already published by "
                           f"{declared[crate]}",
                "fix": "drop the crates_planned entry"})
            continue
        state = "owned" if crate in crates else resolve(crate)
        if state == "free":
            continue
        if state == "owned":
            findings.append({"kind": "error", "subject": crate,
                "message": f"reserved by {repo} but already published "
                           "under the account",
                "fix": "move it from crates_planned to crates"})
        elif state == "foreign":
            findings.append({"kind": NAMESPACE_KIND, "subject": crate,
                "message": f"reserved by {repo} but the crates.io name is "
                           "held by another owner",
                "fix": "rename before first publish "
                       "(money -> decimal-money is the precedent)"})
        else:
            findings.append({"kind": "info", "subject": crate,
                "message": f"reserved by {repo}; crates.io ownership "
                           "could not be verified this run",
                "fix": "re-run online"})
    return findings


def fnmatch(name: str, pattern: str) -> bool:
    if pattern.endswith("*"):
        return name.startswith(pattern[:-1])
    return name == pattern


def audit(man: Manifest, repos: list[dict], crates: dict, pins_by_repo: dict,
          adoption_data: dict | None = None,
          tier_strays: list[str] | None = None,
          resolve=None) -> list[dict]:
    findings: list[dict] = []
    gh = {r["name"]: r for r in repos}
    now = dt.datetime.now(dt.UTC)

    def add(kind: str, subject: str, msg: str, fix: str = "") -> dict:
        finding = {"kind": kind, "subject": subject, "message": msg, "fix": fix}
        findings.append(finding)
        return finding

    # --- manifest vs GitHub ------------------------------------------------
    # Absence is only evidence from a token that could have seen the repo.
    sees_private = token_sees_private_repos()
    missing_kind = "error" if sees_private else "info"
    for name in man.repos:
        if name not in gh:
            if name in FORGEJO_ONLY:
                add("info", name, "Forgejo-only repo (see estate.yml notes)",
                    "no GitHub surface by design")
            elif missing_kind == "error":
                add("error", name, "manifest lists a repo GitHub does not return",
                    "archive it, or fix the name")
            else:
                add("info", name,
                    "manifest repo not visible to this token (private, or gone)",
                    "run the audit with a PAT (`gh auth login`) to verify private repos")
    for name in gh:
        if name in EXCLUDED:
            add("info", name, "intentionally absent from estate.yml",
                EXCLUDED[name])
            continue
        if name not in man.repos:
            add("error", name, "repo is missing from estate.yml",
                "add an entry with area+status, or mark it excluded")

    # --- manifest vs crates.io ---------------------------------------------
    declared: dict[str, str] = {}  # crate -> repo
    for repo, entry in man.repos.items():
        for crate in entry.get("crates", []) or []:
            if crate in declared:
                add("error", crate,
                    f"published by both {declared[crate]} and {repo} in the manifest",
                    "one repo owns the package")
            declared[crate] = repo
            if crate not in crates:
                add("error", crate, "manifest claims a crate that is not published",
                    "publish it or drop the entry")
    for crate, info in sorted(crates.items()):
        if crate not in declared:
            reason = UNCLAIMED_EXEMPT.get(crate)
            if reason:
                add("info", crate, f"published but unclaimed [exempt: {reason}]",
                    "yank it, transfer ownership, or recreate the owning repo")
            else:
                add("error", crate, "published under the account but unclaimed by any repo",
                    "add it to the owning repo's crates list")

    # --- namespace reservations (ADR-0037) ---------------------------------
    # `crates:` holds published names only (checked above), so the names a
    # repo intends to publish had no home in the manifest — and no gate.
    # The one thing crates.io never gives back is a name someone else
    # registered first, which is how `math-kit` the repo ended up unable to
    # exist as `math-kit` the crate. `crates_planned:` is the reservation
    # of record; while online, every reservation is checked against
    # crates.io. Offline the check says so instead of lying by silence.
    planned: dict[str, str] = {}  # crate -> repo that reserves it
    for repo, entry in man.repos.items():
        for crate in entry.get("crates_planned", []) or []:
            if crate in planned:
                add("error", crate,
                    f"reserved by both {planned[crate]} and {repo}",
                    "one repo reserves the name")
            planned[crate] = repo
    if planned:
        if resolve is None:
            add("info", "namespace",
                f"{len(planned)} reserved name(s) not verified (--offline)",
                "re-run online to check reservations against crates.io")
        else:
            findings.extend(namespace_findings(planned, declared, crates, resolve))

    # --- declared sites are reachable --------------------------------------
    # Opt-in: only repos that declare `site:` are checked, and only when they
    # claim `status: live`. An unreachable live site is drift (dead domain,
    # expired deploy), not an error; fix it or flip the status honestly.
    for name, entry in sorted(man.repos.items()):
        site = entry.get("site") or {}
        if site.get("status") != "live":
            continue
        url = site.get("url")
        if not url:
            continue
        try:
            req = urllib.request.Request(url, method="GET",
                                         headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=NET_TIMEOUT) as resp:
                ok = resp.status < 400
        except Exception:
            ok = False
        if not ok:
            add("drift", name, f"declared live site {url} is unreachable",
                "fix the deploy/DNS, or set site status honestly (deploying/dead)")


    # --- pin drift ---------------------------------------------------------
    # Only crates this account publishes are drift-checkable. Consumer repos
    # legitimately exact-pin third-party crates too (reqwest, tokio), and an
    # exact pin on something unpublished is the crate name being wrong.
    #
    # A pin may also be held behind deliberately, when a newer release
    # cannot be consumed yet. Those live in the manifest's `pins` block with
    # the reason, so the audit reports the hold instead of nagging about it
    # forever — and so the reason is reviewable rather than tribal.
    holds: dict[tuple[str, str], str] = {}
    for hold in man.pins_held or []:
        holds[(hold["consumer"], hold["crate"])] = hold["reason"]

    pinned_any: dict[str, str] = {}
    for consumer, (exact, _loose) in pins_by_repo.items():
        for crate, ver in sorted(exact.items()):
            if crate not in crates:
                # An exact pin on a name this account does not publish is
                # only suspicious if the pin cannot resolve AT ALL: repos
                # legitimately exact-pin third-party crates (reqwest,
                # tantivy). If crates.io has the crate at the pinned
                # version, the pin is a working third-party pin — not a
                # finding. If crates.io lacks it, the name is wrong.
                resolves = False
                try:
                    _get_json(f"https://crates.io/api/v1/crates/{crate}/{ver.lstrip('=')}")
                    resolves = True
                except urllib.error.HTTPError as exc:
                    resolves = False  # 404: pinned version does not exist
                    if exc.code != 404:
                        resolves = True  # network/5xx: don't punish the pin
                except Exception:
                    resolves = True  # network failure: keep silent, not noisy
                if resolves:
                    continue
                add("info", crate,
                    f"{consumer} exact-pins {crate} but no such crate is published "
                    "under this account",
                    "check the pin's spelling, or the crates.io owner id")
                continue
            pinned_any[crate] = consumer
            live = crates[crate]["max_stable"]
            if live and ver != live:
                held = holds.get((consumer, crate))
                finding = add("drift", crate,
                    f"{consumer} pins ={ver} but crates.io has {live} "
                    f"(published {crates[crate]['updated']})",
                    (f"held deliberately: {held}" if held
                     else f"bump the pin to ={live}, then fix whatever the bump broke"))
                if held:
                    finding["held"] = held

    # Consumption is a weaker claim than pinning: any version spec counts, in
    # any tracked consumer, including a workspace member that only says
    # `{ workspace = true }`. This is the set the coverage check below may use,
    # and it is deliberately not derived from `pinned_any`, which requires an
    # exact pin that a product repo legitimately does not make.
    composed_by: dict[str, list[str]] = {}
    for consumer, (_exact, loose) in pins_by_repo.items():
        for crate in loose:
            composed_by.setdefault(crate, []).append(consumer)

    # --- coverage debt -----------------------------------------------------
    # A repo's `core` status is satisfied when a consumer pins *any* crate it
    # publishes: sibling crates (derive macros, proc-macro halves, renamed
    # packages) are pulled transitively by that pin, so pinning them
    # separately would just duplicate the lockfile.
    pinned_by_repo: dict[str, set[str]] = {}
    for crate, consumer in pinned_any.items():
        repo = declared.get(crate)
        if repo:
            pinned_by_repo.setdefault(repo, set()).add(crate)

    for crate, repo in sorted(declared.items()):
        if exempt(crate):
            continue
        # Composed at all, by any tracked consumer, exact pin or not.
        consumers = sorted(set(composed_by.get(crate, [])))
        if crate in pinned_any:
            continue
        siblings = pinned_by_repo.get(repo, set())
        if siblings:
            add("debt", crate,
                f"composed only transitively via {', '.join(sorted(siblings))}",
                "fine if intentional; pin it directly if it has its own surface")
            continue
        entry = man.repos[repo]
        if consumers:
            add("debt", crate,
                f"consumed by {', '.join(consumers)} but not exact-pinned by a suite, "
                f"so nothing proves the published artifact still composes (repo {repo})",
                "add it to a consumer suite's exact pins")
            continue
        if entry.get("status") == "core":
            add("error", crate,
                "status=core but no consumer composes it — nothing proves it works",
                "compose it from a consumer repo listed in CONSUMERS, or demote the status")
        else:
            add("debt", crate,
                f"published, composed by no repo listed in CONSUMERS (repo {repo})",
                f"add a suite that wires it, list its consumer in CONSUMERS, "
                f"or record an exemption. Consumers seen: "
                f"{', '.join(sorted(CONSUMERS))}")

    # --- dormancy ----------------------------------------------------------
    for name, entry in sorted(man.repos.items()):
        meta = gh.get(name)
        if not meta or entry.get("status") in ("dormant", "personal"):
            continue
        pushed = (meta.get("pushedAt") or "")[:10]
        if not pushed:
            continue
        age = (now - dt.datetime.fromisoformat(pushed).replace(tzinfo=dt.UTC)).days
        if age > DORMANT_DAYS:
            add("dormant", name,
                f"last push {pushed} ({age}d) but status={entry['status']}",
                f"mark status=dormant, or set a dormancy exemption")

    # --- adoption telemetry (INFO / DEBT, never blocking) -------------------
    if tier_strays:
        add("info", "estate-tiers.json",
            f"{len(tier_strays)} tier entries sit outside the tiers table: "
            f"{', '.join(tier_strays)}",
            "regenerate the file; readers take the `tiers` table only, so "
            "these entries are dead weight as written")
    if adoption_data is None:
        add("info", "adoption",
            f"dev tree not found at {DEV_ROOT}; adoption not measured",
            "clone estate repos under the dev root, or set ESTATE_DEV_ROOT")
    else:
        # Zero-consumer crates older than ADOPTION_DEBT_DAYS are DEBT: a
        # published crate nobody depends on anywhere in the dev tree is a
        # maintenance liability with no consumer to justify it. This is a
        # wider net than the coverage check above, which only sees the
        # CONSUMERS entitlement list; this one sees every local checkout.
        for row in adoption_data["debt"]:
            add("debt", row["crate"],
                f"adoption: published {row['published']} "
                f"({row['age_days']}d ago), zero consumer repos in the "
                f"dev tree (repo {row['repo']})",
                "dogfood it from a consumer repo, or mark it orphan in "
                "estate.yml")

    return findings


# --------------------------------------------------------------------------
# reporting
# --------------------------------------------------------------------------

SEV = {"error": 2, "drift": 1, "debt": 0, "dormant": 0, "info": -1}


def report(findings: list[dict], man: Manifest, repos: list[dict], crates: dict,
           pins_by_repo: dict, adoption_data: dict | None = None) -> None:
    by_kind: dict[str, list[dict]] = {}
    for f in findings:
        by_kind.setdefault(f["kind"], []).append(f)

    print("=" * 72)
    print("ESTATE AUDIT")
    print("=" * 72)
    statuses: dict[str, int] = {}
    areas: dict[str, int] = {}
    for e in man.repos.values():
        statuses[e["status"]] = statuses.get(e["status"], 0) + 1
        areas[e["area"]] = areas.get(e["area"], 0) + 1
    print(f"repos: {len(man.repos)}   crates published: {len(crates)}   "
          f"consumers audited: {len(pins_by_repo)}")
    print("  status: " + "  ".join(f"{k}={v}" for k, v in sorted(statuses.items())))
    print("  area:   " + "  ".join(f"{k}={v}" for k, v in sorted(areas.items())))

    # `pins_by_repo` values are `(exact, loose)` tuples. Summing `len(p)`
    # would count the tuple, not the pins: it reports 2 per consumer no matter
    # how many pins there are.
    n_pins = sum(len(exact) for exact, _loose in pins_by_repo.values())
    n_consumed = len({c for _e, loose in pins_by_repo.values() for c in loose})
    print(f"  exact pins: {n_pins} across {len(pins_by_repo)} consumer repo(s)"
          f"   crates consumed: {n_consumed}")

    for kind in ("error", "drift", "debt", "dormant", "info"):
        items = by_kind.get(kind, [])
        print()
        print(f"--- {kind.upper()} ({len(items)}) " + "-" * (56 - len(kind)))
        if not items:
            print("  none")
            continue
        for f in sorted(items, key=lambda x: (SEV[x["kind"]] * -1, x["subject"])):
            print(f"  {f['subject']}: {f['message']}")
            # A pin held behind on purpose is not drift — it is a filed
            # ask, so it prints once, as the fix line.
            if f["fix"]:
                print(f"      -> {f['fix']}")

    # --- adoption -----------------------------------------------------------
    # INFO-class telemetry: how many published crates the dev tree actually
    # depends on. Feeds the M-5/M-6 budget question ("do consumers exist?")
    # with a measurement instead of an assumption. Never affects the exit
    # code; only its zero-consumer debt rows reach the DEBT section above.
    print()
    print("--- ADOPTION (dev-tree Cargo.lock consumers) " + "-" * 26)
    if adoption_data is None:
        print(f"  not measured: no dev tree at {DEV_ROOT}")
    else:
        print(f"  dev tree: {adoption_data['dev_root']} "
              f"({adoption_data['repos_scanned']} repos with lockfiles)")
        print(f"  published crates: {adoption_data['published']}   "
              f"with >=1 consumer: {adoption_data['adopted']}   "
              f"adoption ratio: {adoption_data['ratio'] * 100:.1f}%")
        rows = sorted(adoption_data["crates"],
                      key=lambda r: (-len(r["consumers"]), r["crate"]))
        for r in rows:
            note = ""
            if r["consumers"]:
                note = f"{len(r['consumers'])} consumer repos: " \
                       f"{', '.join(r['consumers'])}"
            elif "exempt" in r:
                note = f"0 consumer repos [exempt: {r['exempt']}]"
            elif r.get("debt"):
                note = (f"0 consumer repos [DEBT: published "
                        f"{r.get('published', '?')}, "
                        f"{r.get('age_days', '?')}d]")
            else:
                note = (f"0 consumer repos [pending: published "
                        f"{r.get('published', '?')}, "
                        f"{r.get('age_days', '?')}d]")
            print(f"  {r['crate']} ({r['tier']}): {note}")
        mism = adoption_data.get("mismatches") or []
        if mism:
            print(f"  name mismatches (crate name not findable from the "
                  f"repo name - add to the repo-to-crate map in "
                  f"docs/algo-survey-2026-12-04.md): "
                  f"{len(mism)} of {adoption_data['published']}")
            for repo, crate in mism[:12]:
                print(f"    {repo} -> {crate}")
            if len(mism) > 12:
                print(f"    ... and {len(mism) - 12} more (see the "
                      f"adoption JSON)")
    print()
    print()


def sync(man: Manifest, repos: list[dict], crates: dict) -> int:
    """Refresh the auto-derived `_seen` fields in place."""
    gh = {r["name"]: r for r in repos}
    path = man.path
    text = path.read_text()
    changed = 0
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"^  ([A-Za-z0-9._-]+):$", line)
        out.append(line)
        if m and m.group(1) in man.repos:
            name = m.group(1)
            meta = gh.get(name, {})
            seen = {}
            if meta:
                seen["last_push"] = (meta.get("pushedAt") or "")[:10]
                if meta.get("isFork"):
                    seen["fork"] = True
                if meta.get("isArchived"):
                    seen["archived"] = True
                if meta.get("visibility") == "PRIVATE":
                    seen["private"] = True
            for crate in man.repos[name].get("crates", []) or []:
                if crate in crates:
                    seen.setdefault("crate_versions", {})[crate] = crates[crate]["max_stable"]
            # find the block extent to drop stale _seen keys
            j = i + 1
            block = []
            while j < len(lines) and (lines[j].startswith("    ") or not lines[j].strip()):
                block.append(lines[j])
                j += 1
            kept = [b for b in block if not re.match(r"^    _seen", b)]
            if seen:
                indent = "    _seen:"
                kept.insert(0, indent)
                for k, v in seen.items():
                    if k == "crate_versions":
                        for c, cv in v.items():
                            kept.append(f"      {c}: {cv}")
                    elif v is True:
                        kept.append(f"      {k}: true")
                    else:
                        kept.append(f"      {k}: \"{v}\"")
            if kept != block:
                changed += 1
            out.extend(kept)
            out.extend(lines[j:j + 0])
            # skip the old block lines by tracking; handled below
    # The loop above needs index control; redo cleanly with an explicit rewrite.
    return sync_rewrite(path, man, gh, crates, changed)


def sync_rewrite(path: pathlib.Path, man: Manifest, gh: dict, crates: dict,
                 _unused: int) -> int:
    """Rewrite estate.yml with refreshed `_seen` blocks, preserving all other keys."""
    changed = 0
    new_lines: list[str] = []
    lines = path.read_text().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        new_lines.append(line)
        m = re.match(r"^  ([A-Za-z0-9._-]+):$", line)
        if not m or m.group(1) not in man.repos:
            i += 1
            continue
        name = m.group(1)
        i += 1
        block: list[str] = []
        while i < len(lines) and (lines[i].startswith("    ") or not lines[i].strip()):
            if not lines[i].strip() and not any(
                lines[k].startswith("    ") for k in range(i + 1, min(i + 4, len(lines)))
            ):
                break
            block.append(lines[i])
            i += 1
        body = []
        skip_seen = False
        for b in block:
            if re.match(r"^    _seen:", b):
                skip_seen = True
                continue
            if skip_seen:
                # _seen children are indented 6+ spaces; a less-indented or
                # blank-then-dedented line ends the old block.
                if b.startswith("      "):
                    continue
                skip_seen = False
            body.append(b)
        meta = gh.get(name, {})
        seen_lines: list[str] = []
        if meta:
            seen_lines.append("    _seen:")
            if meta.get("last_push") or meta.get("pushedAt"):
                seen_lines.append(f'      last_push: "{(meta.get("pushedAt") or "")[:10]}"')
            if meta.get("isFork"):
                seen_lines.append("      fork: true")
            if meta.get("isArchived"):
                seen_lines.append("      archived: true")
            if meta.get("visibility") == "PRIVATE":
                seen_lines.append("      private: true")
            versions = {
                c: crates[c]["max_stable"]
                for c in (man.repos[name].get("crates", []) or [])
                if c in crates
            }
            if versions:
                for c, v in versions.items():
                    seen_lines.append(f"      {c}: {v}")
        merged = body + seen_lines
        if merged != block:
            changed += 1
        new_lines.extend(merged)
    path.write_text("\n".join(new_lines) + "\n")
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="emit findings as JSON")
    ap.add_argument("--sync", action="store_true", help="refresh _seen metadata")
    ap.add_argument("--offline", action="store_true", help="use the cached snapshot")
    args = ap.parse_args()

    if not MANIFEST.exists():
        print(f"no manifest at {MANIFEST}", file=sys.stderr)
        return 2

    try:
        man = Manifest(MANIFEST)
    except Exception as exc:  # noqa: BLE001
        print(f"manifest unreadable: {exc}", file=sys.stderr)
        return 2

    schema_problems = man.problems() + man.pin_problems()

    resolve = None  # namespace checks are online-only (ADR-0037)
    cache = load_cache()
    if args.offline:
        if not cache:
            print("no cache and --offline given; run without --offline first", file=sys.stderr)
            return 2
        repos, crates = cache["repos"], cache["crates"]
        pins_by_repo = cache["pins"]
    else:
        try:
            repos = fetch_repos()
            crates = fetch_crates()
            pins_by_repo = {c: fetch_consumer_pins(c) for c in CONSUMERS}
            resolve = make_namespace_resolver(crates)
        except (urllib.error.URLError, subprocess.CalledProcessError, OSError) as exc:
            if cache:
                print(f"warn: network failed ({exc}); falling back to cache", file=sys.stderr)
                repos, crates = cache["repos"], cache["crates"]
                pins_by_repo = cache["pins"]
            else:
                print(f"network failed and no cache: {exc}", file=sys.stderr)
                return 2
        save_cache({"repos": repos, "crates": crates, "pins": pins_by_repo,
                    "fetched_at": dt.datetime.now(dt.UTC).isoformat()})

    if args.sync:
        n = sync_rewrite(MANIFEST, man, {r["name"]: r for r in repos}, crates, 0)
        print(f"synced {n} repo block(s) in {MANIFEST.relative_to(ROOT)}")
        return 0

    # Adoption is a local measurement (dev-tree lockfiles); it runs in both
    # online and offline modes. An empty tree means "not measured", never
    # "zero adoption" -- see adoption().
    tiers, tier_strays = load_tiers()
    dev_tree = scan_dev_tree(DEV_ROOT)
    adoption_data = adoption(man, crates, dev_tree, tiers) if dev_tree else None

    findings = audit(man, repos, crates, pins_by_repo, adoption_data,
                     tier_strays, resolve)
    for p in schema_problems:
        findings.insert(0, {"kind": "error", "subject": "estate.yml",
                            "message": p, "fix": "fix the schema"})

    if args.json:
        print(json.dumps({
            "repos": len(man.repos),
            "crates": len(crates),
            "pins": {k: len(v) for k, v in pins_by_repo.items()},
            "adoption": adoption_data,
            "findings": findings,
        }, indent=1))
    else:
        report(findings, man, repos, crates, pins_by_repo, adoption_data)

    return 1 if any(f["kind"] == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())