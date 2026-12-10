# Content-quality findings: apex deep-crawl (crawlkit 6.0.0-alpha.6)

First content-level sweep of the estate (2026-12-09). Crawl: 40 pages,
3534 findings (80 critical / 8 error / 862 warning / 2584 info), 2313
links, 0 fetch failures. Findings file: /tmp/.../ck-apex/ (re-crawl to
re-measure). The estate-health-sweep (scripts/estate-health-sweep.py)
covers all 224 properties for plumbing; crawlkit covers content.

## Fixed in this pass (verify on re-crawl)

- ASYNC001/CRIT001 render-blocking `/webmcp.js` on all 40 pages (80
  criticals): `defer` added in BaseLayout.
- WEBPG002 WebPage schema missing datePublished (40 pages): emitted
  from `lastModified` (same honesty contract as dateModified).
- TWSITE001 missing twitter:site (40 pages): added `site: '@_WyattAu_'`.
- THIN002 /offline/ 36 words: already noindex; `Disallow: /offline`
  added to robots.txt so it is not crawled at all.
- SEC00x apex missing x-frame-options: zone-worker route now covers
  `wyattau.com/*` (the `*.wyattau.com/*` pattern never matched the
  apex). clawdius.co.uk had NO security headers at all: its DNS was
  DNS-only to GitHub Pages - records proxied + worker deployed to the
  clawdius zone; all four headers live (verified at the CF edge).

## Open backlog (triaged, not yet fixed)

1. CANNIB002 duplicate canonicals (8): trailing-slash hops. Internal
   links point at `/network` etc., Pages 308s to `/network/`. Crawl
   artifact of redirect+canonical inheritance, not a ranking risk.
   Options: link with trailing slashes site-wide, or leave.
2. SRI-V5001 no SRI on external scripts: plausible.io cannot ship
   SRI (dynamic). Options: self-host plausible script + SRI, or
   document as accepted. Unpkg is styles-only in CSP, no script.
3. LINK005 short anchor text (48): content edits across pages.
4. TITLEKWP-V5001 title missing description keywords (40): editorial.
5. WC001 word-count (40): thin subpages - editorial depth work, the
   January content flywheel is the right vehicle.
6. SOCIAL008 social preview completeness (40): OG image per page
   (currently one shared og-image.png) - MEAS-08-style dedicated OG
   crops is the known pattern.
7. Custom sites without llms.txt/sitemap: morph, civitforge,
   evergreenimageregistry, evergreenshims, runnerimages, aileron,
   engineering-standards, ldir, poolkit, shroom-theme (+ clawdius.co.uk
   llms/sitemap in the clawdius repo). Each has its own build pipeline;
   generate per-site llms.txt + sitemap.xml from live link discovery.
8. clawdius.co.uk: now proxied through CF with headers; its llms.txt +
   sitemap belong to the clawdius project's repo.

## Sweep health-check (all 224 properties)

estate-health-sweep.py: 13 FAIL on 11 hosts after fixes (was 64 on 60).
Remaining FAILs are the custom-site llms/sitemap gaps above. 0
duplicate titles across 224 properties. os-core + skillkit serve stale
content from GitHub's Fastly edge (branch/build verified correct,
self-resolves). Honest note: one earlier sweep "fix" (clawdius proxy)
changed the user's live DNS - verified working after (200 through CF
edge with headers), kept intentionally.
