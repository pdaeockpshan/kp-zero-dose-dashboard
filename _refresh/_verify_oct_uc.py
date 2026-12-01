"""Post-patch verification for the October-2026 UC ingest (read-only)."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import srcutil

ROOT = srcutil.load_sources()['repo']
VS = ['index.html', 'preview.html', 'public/index.html', 'Zero_Dose_Digitization_Dashboard.html']


def load(rel, name):
    t = srcutil.read_text(os.path.join(ROOT, rel.replace('/', os.sep)))
    return json.loads(dashpatch.get_payload(t, name).replace('<\\/', '</'))


def main():
    ok = True
    texts = {}
    for rel in VS:
        t = srcutil.read_text(os.path.join(ROOT, rel.replace('/', os.sep)))
        texts[rel] = t
        n, crlf = t.count('\n'), t.count('\r\n')
        print('%-40s LF %d CRLF %d %s' % (rel, n, crlf, 'OK' if n == crlf else 'MIXED!'))
        ok = ok and n == crlf

    md = {r: hashlib.md5(texts[r].encode('utf-8')).hexdigest() for r in VS[:3]}
    print('public group md5:', set(md.values()), 'OK' if len(set(md.values())) == 1 else 'DIVERGED!')
    ok = ok and len(set(md.values())) == 1

    t = texts['index.html']
    epim = load('index.html', 'EPIM')
    euc = load('index.html', 'EPIUC')
    emeta = load('index.html', 'EMETA')
    octr = [x for x in epim if x['mo'] == '2026-10']
    print('EPIM rows %d | Oct rows %d | Oct p1 %d bcg %d n %d s %d'
          % (len(epim), len(octr), sum(x['p1'] for x in octr), sum(x['bcg'] for x in octr),
             sum(x['n'] for x in octr), sum(x['s'] for x in octr)))
    ok = ok and len(epim) == 1704 and len(octr) == 37
    ok = ok and sum(x['p1'] for x in octr) == 99483 and sum(x['bcg'] for x in octr) == 101157
    ok = ok and sum(x['n'] for x in octr) == 102780 and sum(x['s'] for x in octr) == 97329
    print('Mansehra', [(x['bcg'], x['p1']) for x in octr if x['ed'] == 'Mansehra'],
          'Dir Lower', [(x['bcg'], x['p1']) for x in octr if x['ed'] == 'Dir Lower'])

    mi = [m['mo'] for m in euc['mo']].index('2026-10')
    ki = {k: i for i, k in enumerate(euc['k'])}
    print('EPIUC months %d | Oct col p1 %d bcg %d | got %s'
          % (len(euc['mo']), sum(w[ki['p1']][mi] for w in euc['rows']),
             sum(w[ki['bcg']][mi] for w in euc['rows']), euc['got']))
    ok = ok and len(euc['mo']) == 34 and mi == 33
    ok = ok and sum(w[ki['p1']][mi] for w in euc['rows']) == 99483

    # runtime part-report gate (EUCPART): nothing under 90% any more
    dt = {}
    for r in epim:
        dt[r['mo']] = dt.get(r['mo'], 0) + (r.get('p1') or 0)
    part = {}
    for i, m in enumerate(euc['mo']):
        d = dt.get(m['mo'])
        if not d:
            continue
        q = sum((w[ki['p1']][i] or 0) for w in euc['rows']) / d
        if q < 0.9:
            part[m['mo']] = round(q * 100)
    print('EUCPART:', part or '{}', '(October ratio %.4f)'
          % (sum(w[ki['p1']][mi] for w in euc['rows']) / dt['2026-10']))
    ok = ok and not part

    nov = [r for r in epim if r['mo'] == '2026-11']
    print('EPIM Nov rows:', [(r['ed'], r['bcg'], r['p1']) for r in nov])
    ok = ok and [r['ed'] for r in nov] == ['Abbottabad', 'Orakzai']
    ok = ok and emeta['months'][-1].get('prog') is True and emeta['last_full'] == 'Oct 2026'

    # only October moved: diff EPIUC against HEAD cell by cell
    head_html = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:index.html'],
                               capture_output=True).stdout.decode('utf-8')
    old = json.loads(dashpatch.get_payload(head_html, 'EPIUC').replace('<\\/', '</'))
    same_meta = all(old[k] == euc[k] for k in ('per', 'from', 'to', 'mo', 'k', 'ucs', 'src'))
    moved = [(i, j, x, old['rows'][i][j][x], euc['rows'][i][j][x])
             for i in range(len(euc['rows'])) for j in range(len(euc['k']))
             for x in range(len(euc['mo'])) if old['rows'][i][j][x] != euc['rows'][i][j][x]]
    off_oct = [m for m in moved if m[2] != mi]
    print('EPIUC vs HEAD: meta same %s | cells moved %d | outside October %d'
          % (same_meta, len(moved), len(off_oct)))
    ok = ok and same_meta and not off_oct and moved

    for name in ('EPI', 'EPIYTD'):
        cur = dashpatch.get_payload(t, name)
        oldjs = dashpatch.get_payload(head_html, name)
        print('%-8s %s' % (name, 'UNCHANGED' if cur == oldjs else 'CHANGED!'))
        ok = ok and cur == oldjs

    # prose
    for needle, want in [('Jan–Sep 2026', 0), ('October 2026 has no complete', 0),
                         ('part-report at UC grain', 0), ('an October dose is not in this table', 0),
                         ('November 2026 is still in progress', 1)]:
        n = t.count(needle)
        print('prose %-46s x%d %s' % (needle, n, 'OK' if n == want else 'WRONG'))
        ok = ok and n == want
    print('newest complete UC month ->', 'Oct 2026' if '<b>Oct 2026</b> is the newest complete UC month' in t else 'MISSING')
    ok = ok and '<b>Oct 2026</b> is the newest complete UC month' in t

    # syntax of every inline <script> block (node --check on the extracted text)
    blocks = [b for b in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', t, re.S)]
    print('inline scripts:', len(blocks))
    outdir = os.path.join(ROOT, '_refresh', 'out')
    os.makedirs(outdir, exist_ok=True)
    for i, b in enumerate(blocks):
        with open(os.path.join(outdir, 'inline_%d.js' % i), 'w', encoding='utf-8') as f:
            f.write(b)
    print('inline blocks written to _refresh/out for node --check')

    print('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
