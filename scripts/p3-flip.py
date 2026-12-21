#!/usr/bin/env python3
"""p3-flip.py — P3 bulk caller flip (GitHub rust-kit callers -> Forgejo callers).

Scan the estate tree, generate .forgejo/workflows/quality.yml per caller repo,
validate against the kit's real workflow_call inputs. DRY by default: output
lands in /tmp/opencode/p3-waves/<tier>/<repo>.quality.yml. Bulk install is a
GATED later step (fires only after kit-fj-v2 is verified on the stable forgejo).

Usage:
  p3-flip.py --scan                     # census: tier-ordered caller table
  p3-flip.py --gen-all [--tag kit-fj-v2]  # generate + validate all (dry, staging dir)
  p3-flip.py --gen <repo> [--tag ...]     # single repo (dry)
"""
import os, re, sys, glob, argparse
import yaml

EST = os.path.expanduser('~/dev/src/github.com/WyattAu')
KIT = f'{EST}/engineering-standards/.forgejo/workflows/rust-kit.yml'
OUT = '/tmp/opencode/p3-waves'
TIER_ORDER = {'a': 0, 'b': 1, 'c': 2}

def kit_inputs():
    doc = yaml.safe_load(open(KIT))
    on = doc.get(True) or doc.get('on') or {}
    return set(((on.get('workflow_call') or {}).get('inputs') or {}).keys())

def scan():
    rows_by_repo = {}
    for wf in glob.glob(f'{EST}/*/.github/workflows/*.yml'):
        try:
            text = open(wf).read()
        except OSError:
            continue
        if 'rust-kit.yml' not in text:
            continue
        repo = wf.split('/')[-4]
        if repo == 'engineering-standards':
            continue
        try:
            doc = yaml.safe_load(text)
        except yaml.YAMLError as e:
            rows.append(('?', repo, {}, False, f'YAML ERROR: {e}'))
            continue
        jobs = (doc or {}).get('jobs') or {}
        tier, withmap, secrets, err = None, {}, False, None
        for j in (jobs or {}).values():
            if isinstance(j, dict) and 'rust-kit' in str(j.get('uses', '')):
                withmap = dict(j.get('with') or {})
                secrets = j.get('secrets') == 'inherit'
                tier = str(withmap.get('tier', 'a'))
        prev = rows_by_repo.get(repo)
        # canonical caller wins: an existing parse beats an error; quality.yml beats others
        if prev is None or (prev[4] and not err) or ('quality.yml' in wf and not prev[5].endswith('quality.yml')):
            rows_by_repo[repo] = (tier or 'a', repo, withmap, secrets, err, wf)
    rows = [r[:5] for r in rows_by_repo.values()]
    rows.sort(key=lambda r: (TIER_ORDER.get(r[0], 9), r[1]))
    return rows

TEMPLATE = """name: quality
on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: '{cron}'
permissions:
  contents: read
jobs:
  quality:
    uses: wyatt_admin/engineering-standards/.forgejo/workflows/rust-kit.yml@{tag}
    with:
      depth: auto
{withblock}
    secrets: inherit
"""

def cron_for(repo, tier):
    """ADR-0036 nightly stagger: tier-a days 0-2, b 3-4, c 5-6; hour/minute hash-spread."""
    import hashlib
    h = int(hashlib.md5(repo.encode()).hexdigest(), 16)
    day_base, spread = {'a': (0, 3), 'b': (3, 2), 'c': (5, 2)}[tier]
    day = day_base + (h >> 8) % spread
    hour = 1 + (h >> 16) % 4
    minute = h % 60
    return f'{minute} {hour} * * {day}'


def fmt_val(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    s = str(v)
    return s if re.fullmatch(r'[A-Za-z0-9_./ -]+', s) else repr(s)

def gen(withmap, tag, valid_inputs, repo='x', tier='a'):
    wm = dict(withmap)
    wm['runs-on'] = wm.get('runs-on', 'kit-rust')
    lines = []
    for k, v in wm.items():
        if valid_inputs and k not in valid_inputs:
            raise ValueError(f'input {k!r} not in kit schema')
        lines.append(f'      {k}: {fmt_val(v)}')
    return TEMPLATE.format(tag=tag, cron=cron_for(repo, tier), withblock='\n'.join(lines))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scan', action='store_true')
    ap.add_argument('--gen-all', action='store_true')
    ap.add_argument('--gen', metavar='REPO')
    ap.add_argument('--tag', default='kit-fj-v2')
    args = ap.parse_args()
    valid = kit_inputs()
    rows = scan()
    if args.scan:
        print(f'kit inputs ({len(valid)}):', ', '.join(sorted(valid)))
        print(f'{"tier":4} {"repo":40} inputs')
        for tier, repo, wm, sec, err in rows:
            print(f'{tier:4} {repo:40} {",".join(sorted(wm)) or "-"}{err or ""}')
        from collections import Counter
        print('total:', len(rows), dict(Counter(r[0] for r in rows)))
        return
    if args.gen_all:
        os.makedirs(OUT, exist_ok=True)
        done, errs = 0, []
        for tier, repo, wm, sec, err in rows:
            if err:
                errs.append((repo, err)); continue
            if os.path.exists(f'{EST}/{repo}/.forgejo/workflows/quality.yml'):
                continue  # already flipped (pilot cohort)
            try:
                out = gen(wm, args.tag, valid, repo, tier)
            except ValueError as e:
                errs.append((repo, str(e))); continue
            d = f'{OUT}/tier-{tier}'
            os.makedirs(d, exist_ok=True)
            open(f'{d}/{repo}.quality.yml', 'w').write(out)
            yaml.safe_load(out)  # parse check
            done += 1
        print(f'generated {done} callers into {OUT}/tier-*/', f'errors: {len(errs)}')
        for repo, e in errs:
            print(f'  ERR {repo}: {e}')
        return
    if args.gen:
        for tier, repo, wm, sec, err in rows:
            if repo == args.gen:
                print(gen(wm, args.tag, valid, repo, tier))
                return
        print(f'{args.gen}: no rust-kit caller found', file=sys.stderr); sys.exit(1)
    ap.print_help()

if __name__ == '__main__':
    main()
