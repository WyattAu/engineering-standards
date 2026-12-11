# Product-lane roadmap — skeleton for adoption

Status: DRAFT skeleton (2026-12-10) generated from the estate audits
(pages-full-audit, ops-audit CF Pages freshness, estate-health-sweep).
Every item is **owner-gated**: this document inventories surfaces and
proposes work; adoption and priorities are the owner's.

## Why this lane needs its own roadmap

The authority estate (ROADMAP-2027-2031) and the quant workshop
(ROADMAP-QUANT) are self-operating. The product surfaces are not:
four product efforts share one human, and three of them have stale
or missing surfaces that the weekly loop now flags automatically.
This skeleton makes the staleness classification explicit so prune /
revive decisions are one pass, not archaeology.

## Surface inventory (audited 2026-12-10)

### RankHub
| Surface | State | Finding |
|---|---|---|
| rankhub.app | live product | DO worker `rankhub-do-production` healthy; public API documented |
| rankhub-docs | CF Pages, 175d stale | superseded or stale — decision needed |
| rankhub-app | CF Pages, 73d stale | same |
| Forgejo repos | RankHub, Rankhub_app | active |

Candidate items `[owner]`:
- Decide: rankhub-docs/rankhub-app revival or archival (301 if retired).
- The estate's crawlkit rank tracking is a rank DATA SOURCE — a
  RankHub × estate integration (estate properties on rankhub.app)
  remains a product idea, not committed.

### clawdius
| Surface | State | Finding |
|---|---|---|
| clawdius.co.uk | live, now proxied (headers fixed 2026-12-10) | llms.txt + sitemap missing (product repo) |
| clawdius-landing / clawdius-docs | CF Pages, 204d stale | superseded relics — prune candidates |
| proofs program | Lean THM-1..9 in trade-tester | active |

Candidate items `[owner]`:
- Add llms.txt + sitemap.xml to the clawdius site repo (mechanical).
- Prune the two 204d Pages relics (301 to clawdius.co.uk).

### QuestHive
| Surface | State | Finding |
|---|---|---|
| questhive.io | live product domain | — |
| questhive-terminal / -app / -docs / -landing | CF Pages, 200-234d stale | frozen product surfaces |

Candidate items `[owner]`:
- Prune-or-revive decision per surface (the 2022-era product pages
  may conflict with the current questhive.io story).

### Hosting
| Surface | State | Finding |
|---|---|---|
| hosting-api, hosting-dashboard | repos without product surfaces | 2 repos in the estate with no live surface |
| Customer dashboard | referenced in trade-tester docs | — |

Candidate items `[owner]`:
- Landing pages via gen-repo-landings (mechanical, agent-adoptable),
  or explicit no-surface decision.

### KP ecomm `[owner lane — coordination only]`
- KBTR_web runs-on `general` matches no runner.
- docker02-runner01 advertises `docker-host` without workstation binds.
- EWNZ delisted in Yahoo (catalog note); etf-db duplicate tickers
  (EWT/EIS/EWO ×2) — editorial decision (89→86 invalidates published
  baselines).

## Prune queue (mechanical, owner-approved list required)

12 superseded CF Pages relics: questhive ×4, clawdius-landing,
clawdius-docs, rankhub-docs, rankhub-app, flutterfolio (411d),
wyattsnotes-university/qualifications/infrastructure (149d, source
unchanged since July — legitimately stable, revisit only). Prune =
delete project + 301 where backlinks exist. NOT executed without the
owner's list.

## Adoption protocol

1. Owner edits priorities (or says "adopt as-is").
2. Items marked mechanical (landings, llms/sitemap, checksums) are
   agent-executable on request.
3. Prune items execute only against an explicit named list.
4. This file is re-audited at each quarterly review (WF-3): staleness
   numbers come from ops-audit, not hand-maintenance.
