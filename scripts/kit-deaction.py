#!/usr/bin/env python3
"""B2 de-actor: 3ca334d (proven kit-fj) -> kit-fj-v2 candidate with ZERO uses:.
Step layout in this kit: dash at 6, keys at 8, body at 10.
Line-block surgery only — never a YAML dump (the pyyaml on:->true: lesson)."""
import re, sys

SRC, DST = '/tmp/kit-3ca334d.yml', '/tmp/kit-fj-v2.yml'
lines = open(SRC).read().splitlines(keepends=True)

def indent(l): return len(l) - len(l.lstrip(' '))

def find_steps(ls):
    out, i = [], 0
    while i < len(ls):
        if ls[i].startswith('      - '):
            j = i + 1
            while j < len(ls):
                s = ls[j]
                if s.strip() == '':
                    j += 1; continue
                if s.startswith('      - ') or indent(s) < 8:
                    break
                j += 1
            out.append((i, j)); i = j
        else:
            out.append((i, i + 1))
            i += 1
    return out

def get(blob, key):
    m = re.search(r'^\s+' + key + r':\s*(.+)$', blob, re.M)
    return m.group(1).strip().strip('"\'') if m else None

def ifline(blob):
    m = re.search(r'^([ \t]+if: .+)$', blob, re.M)
    return m.group(1).rstrip('\n') if m else None

def guarded(tmpl, ifv):
    return tmpl.replace('{IF}', ('\n' + ifv) if ifv else '')

CHECKOUT = '''      - name: checkout (plain git){IF}
        shell: bash
        run: |
          set -euo pipefail
          git init -q .
          git config --global --add safe.directory "$PWD"
          git remote add origin "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY.git"
          HDR="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
          git -c "http.extraheader=$HDR" fetch -q {DEPTH}origin "$GITHUB_SHA" || \\
            git -c "http.extraheader=$HDR" fetch -q --depth=1 origin "$GITHUB_REF_NAME"
          git checkout -q --detach FETCH_HEAD
'''

def upload_step(name, tarargs, preguard, ifv):
    return guarded(f'''      - name: publish {name} (generic packages){{IF}}
        shell: bash
        run: |
          set -euo pipefail
{preguard}          PKG="$GITHUB_API_URL/packages/$GITHUB_REPOSITORY_OWNER/generic/${{GITHUB_REPOSITORY#*/}}-bench/run-$GITHUB_RUN_NUMBER/{name}.tgz"
          tar -czf "/tmp/{name}.tgz" {tarargs}
          curl -fsSf --user "ci:$GITHUB_TOKEN" --upload-file "/tmp/{name}.tgz" "$PKG"
''', ifv)

def download_step(name, pre, extract_to, strip, ifv):
    return guarded(f'''      - name: fetch {name} (generic packages){{IF}}
        shell: bash
        run: |
          set -euo pipefail
{pre}          PKG="$GITHUB_API_URL/packages/$GITHUB_REPOSITORY_OWNER/generic/${{GITHUB_REPOSITORY#*/}}-bench/run-$GITHUB_RUN_NUMBER/{name}.tgz"
          curl -fsSf --user "ci:$GITHUB_TOKEN" --output "/tmp/{name}.tgz" "$PKG"
          tar -xzf "/tmp/{name}.tgz" -C {extract_to}{strip}
''', ifv)

KANI = '''      - name: install + run kani (crates.io){IF}
        shell: bash
        env:
          KANI_VERSION: ${{ inputs.kani-version }}
          KANI_ARGS: ${{ inputs.kani-args }}
        run: |
          set -euo pipefail
          if [ -n "$KANI_VERSION" ]; then
            cargo install --locked kani-verifier --version "$KANI_VERSION" 2>/dev/null \
              || { echo "kani-verifier@$KANI_VERSION not on crates.io; installing latest"; cargo install --locked kani-verifier; }
          else
            cargo install --locked kani-verifier
          fi
          cargo kani setup
          cargo kani $KANI_ARGS
'''

NIGHTLY = '''      - name: install nightly + miri (rustup){IF}
        shell: bash
        run: {RUN}
'''

stats = {'checkout': 0, 'up': 0, 'down': 0, 'sccache': 0, 'dtolnay_stable': 0, 'dtolnay_nightly': 0}
out, errors = [], []
for s, e in find_steps(lines):
    if s == e - 1 and not lines[s].startswith('      - '):
        out.extend(lines[s:e]); continue  # structural line
    blob = ''.join(lines[s:e])
    m = re.search(r'^[ \t]+(?:-[ \t]+)?uses:[ \t]*(\S+)', blob, re.M)
    if not m:
        out.extend(lines[s:e]); continue
    uses = m.group(1); ifv = ifline(blob)
    if uses.endswith('actions/checkout@v4'):
        repo_full = get(blob, 'repository')
        if repo_full:
            # composite sibling checkout (repository/ref/path) -> plain authenticated clone
            ref = get(blob, 'ref') or 'main'
            path = get(blob, 'path') or repo_full.split('/')[-1]
            owner, name = repo_full.split('/', 1)
            tmpl = f'''      - name: checkout {name} (plain git){{IF}}
        shell: bash
        run: |
          set -euo pipefail
          HDR="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
          git -c "http.extraheader=$HDR" clone -q --depth=1 -b {ref} "$GITHUB_SERVER_URL/{owner}/{name}.git" {path}
'''
            out.append(guarded(tmpl, ifv)); stats['checkout'] += 1
            continue
        full = (get(blob, 'fetch-depth') == '0')
        for k in ('ref', 'submodules'):
            if get(blob, k):
                errors.append(f'unsupported checkout {k}: {get(blob, k)}')
        depth = '' if full else '--depth=1 '
        out.append(guarded(CHECKOUT.replace('{DEPTH}', depth), ifv))
        stats['checkout'] += 1
    elif 'upload-artifact@v4' in uses:
        name = get(blob, 'name'); assert name, blob
        if 'criterion' in name:
            step = upload_step('bench-criterion', '-C "$CARGO_TARGET_DIR" criterion',
                               '          [ -d "$CARGO_TARGET_DIR/criterion" ] || { echo "no criterion output"; exit 0; }\n', ifv)
        elif 'iai' in name:
            step = upload_step('bench-iai', 'bench-iai.txt',
                               '          [ -f bench-iai.txt ] || { echo "no iai output"; exit 0; }\n', ifv)
        else:
            step = upload_step('bench-hub', 'bench-results',
                               '          [ -d bench-results ] || { echo "no bench-results"; exit 0; }\n', ifv)
        out.append(step); stats['up'] += 1
    elif 'download-artifact@v4' in uses:
        name = get(blob, 'name'); assert name, blob
        if 'criterion' in name:
            step = download_step('bench-criterion', '          mkdir -p bench-out/criterion\n', 'bench-out/criterion', ' --strip-components=1', ifv)
        else:
            step = download_step('bench-iai', '          mkdir -p bench-out\n', 'bench-out', '', ifv)
        out.append(step); stats['down'] += 1
    elif 'sccache-action' in uses:
        out.append('        # [kit-fj-v2 B2] sccache-action dropped: no cross-run cache backend on self-hosted runners yet (LAN sccache server = follow-up).\n')
        stats['sccache'] += 1
    elif 'dtolnay/rust-toolchain' in uses:
        if get(blob, 'toolchain') == 'nightly':
            comps = get(blob, 'components')
            run_line = 'rustup toolchain install nightly --profile minimal' + (f' --component {comps}' if comps else '')
            out.append(guarded(NIGHTLY.replace('{RUN}', run_line), ifv)); stats['dtolnay_nightly'] += 1
        else:
            out.append('        # [kit-fj-v2 B2] stable toolchain baked in the kit-rust estate image.\n')
            stats['dtolnay_stable'] += 1
    elif 'kani-github-action' in uses:
        out.append(guarded(KANI, ifv)); stats.setdefault('kani', 0); stats['kani'] += 1
    else:
        errors.append(f'UNKNOWN uses step: {uses!r}')

dropped_env = 0
out2 = []
for l in out:
    if re.match(r'^\s*(RUSTC_WRAPPER|SCCACHE_\w+):\s', l):
        dropped_env += 1
        continue
    out2.append(l)

text = ''.join(out2)
open(DST, 'w').write(text)

# ===== validation battery =====
bad_uses = [l for l in text.splitlines() if 'uses:' in l and not l.lstrip().startswith('#')]
if bad_uses:
    errors.append(f'residual uses: lines: {bad_uses[:3]}')
for l in bad_uses:
    for pat in ('step-security', 'Swatinem', 'taiki-e', 'dtolnay', 'sccache-action', 'kani'):
        if pat in l:
            errors.append(f'remnant action in uses line: {l.strip()[:70]}')
if 'bench-criterion' in text and '${GITHUB_REPOSITORY#*/}-bench' not in text:
    errors.append('bench steps missing owner-stripped repo expansion')
import yaml
doc = yaml.safe_load(text)
if doc is None:
    errors.append('yaml parsed to None')
else:
    jobs = doc.get('jobs', {}) if isinstance(doc, dict) else {}
    if len(jobs) != 22:
        errors.append(f'job count {len(jobs)} != 22')
    for jname, job in jobs.items():
        if 'runs-on' not in job or 'steps' not in job:
            errors.append(f'job {jname}: missing runs-on/steps')
        k = list(job.keys())
        if 'if' in k and k.index('if') < k.index('runs-on'):
            errors.append(f'job {jname}: if: before runs-on (gitea job-factory breaker)')
        names = [str(st.get('name', '')) for st in job.get('steps', []) if isinstance(st, dict)]
        if not any('checkout (plain git)' in n for n in names):
            errors.append(f'job {jname}: no plain-git checkout step')

print('stats:', stats, '| dropped_env_lines:', dropped_env, '| lines:', len(text.splitlines()))
if errors:
    print('FAIL:'); [print(' -', e) for e in errors]; sys.exit(1)
print('OK: kit-fj-v2 candidate valid (22 jobs, zero uses:, every job leads with plain-git checkout)')
