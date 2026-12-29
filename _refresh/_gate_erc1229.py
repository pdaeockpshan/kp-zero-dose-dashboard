r"""Gate the 29-Dec EPI compliance-table round on the master only.

CRLF purity, every inline script under node --check, the retired buttons gone, the new globals
defined once, and both payloads re-read out of the HTML to prove the figures the page now draws.

Usage: python _refresh/_gate_erc1229.py
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NODE = r'C:\Users\HD\AppData\Local\Programs\Qoder\.qoder-versions\0.4.8\Qoder.exe'
FILE = os.path.join(REPO, 'index.html')

bad = []


def ck(ok, msg):
    print(('  ok  ' if ok else ' FAIL ') + msg)
    if not ok:
        bad.append(msg)


raw = io.open(FILE, 'rb').read()
print('%s: %d bytes, md5 %s' % (os.path.basename(FILE), len(raw), hashlib.md5(raw).hexdigest()))
lf = raw.count(b'\n') - raw.count(b'\r\n')
ck(lf == 0, 'pure CRLF (bare LF = %d, CRLF = %d)' % (lf, raw.count(b'\r\n')))
t = raw.decode('utf-8')

# ---- inline scripts ----
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', t, re.S)
print('%d inline script blocks' % len(blocks))
tmp = os.path.join(HERE, 'out', '_gate_blocks')
if not os.path.isdir(tmp):
    os.makedirs(tmp)
for n, b in enumerate(blocks):
    p = os.path.join(tmp, 'b%02d.js' % n)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(b)
    env = dict(os.environ, ELECTRON_RUN_AS_NODE='1')
    r = subprocess.run([NODE, '--check', p], capture_output=True, env=env)
    ck(r.returncode == 0, 'block %d (%d chars) node --check: %s'
       % (n, len(b), r.stderr.decode('utf-8', 'replace').strip()[:200]))

# ---- markers ----
for probe in ('ECIDS.forEach(ecRender);', 'function ecDrawUC(){', 'function ecDrawLG(', 'id="ecRVB"',
              'id="ecAGB"', 'id="ecDGB"', 'id="ecRFB"', '.ecbar{display:flex',
              "EPIFM:'Field monitoring by district'", "EPIZC:'RCA coverage by union council'",
              'id="cntAGt"', 'id="cntDGt"'):
    ck(probe in t, 'present: %s' % probe)
for gone in ('btnAGcsv', 'btnDGcsv', 'btnRFcsv', 'btnRVcsv', "same selection as the charts above",
             "table('tAG',LA,TA,'Organisation')"):
    ck(gone not in t, 'retired: %s' % gone)
for name in ('ECSC', 'ecBar', 'ecMonths', 'ecDrawRV', 'ecDrawLG', 'ecDrawUC', 'ecDL', 'ecOk', 'ECVK',
             'ecDvLab', 'ecKeyLab', 'ecDlab', 'ecDlnk', 'ecBind'):
    n = len(re.findall(r'\b(?:const|let|function)\s+' + name + r'\b', t))
    ck(n == 1, '%s defined once (found %d)' % (name, n))

# ---- scope of the compliance module ----
# divLabel lives inside the zero-dose register block's IIFE, so calling it here throws
# ReferenceError at the first ecRender and every compliance table goes empty with an empty console.
# 29-Dec: found only in the browser, after the gate had passed on syntax and markers alone.
a = t.find('// ---------- per-table scope for the EPI compliance tables ----------')
b = t.find('function renderERv(){', a)
ck(a >= 0 and b > a, 'compliance module span located')
seg = t[a:b] if a >= 0 and b > a else ''
ck('divLabel(' not in seg, 'no IIFE-local divLabel call inside the compliance module')
ck(seg.count('const ecDvLab=') == 1, 'module-local ecDvLab defined once (%d)' % seg.count('const ecDvLab='))
ck(seg.count('ecDvLab(') == 4, 'ecDvLab used at all four label sites (%d)' % seg.count('ecDvLab('))
# dz() is the zero-dose register's district jump and nothing binds it inside these tables, so the
# cells would render as links that do nothing. ecDlnk carries this module's own handler instead.
ck('dz(emDist' not in seg, 'no unbound dz() district cell inside the compliance module')
ck(seg.count('ecDlnk(k,g.ed)') == 2, 'both district cells use the bound link (%d)' % seg.count('ecDlnk(k,g.ed)'))
ck(seg.count('ecDL(k,H,DR);ecBind(k);') == 2, 'both district tables bind their links (%d)' % seg.count('ecDL(k,H,DR);ecBind(k);'))
ck(seg.count('function ecBind(') == 1 and seg.count('const ecKeyLab=') == 1, 'link helpers defined once')

# ---- payloads, parsed out of the page ----
def const_json(name):
    m = re.search(r'const %s\s*=\s*' % name, t)
    s = m.end()
    d, q, esc, end = 0, None, False, -1
    for j in range(s, len(t)):
        c = t[j]
        if q:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == q:
                q = None
            continue
        if c in '"\'':
            q = c
        elif c in '[{':
            d += 1
        elif c in ']}':
            d -= 1
            if d == 0:
                end = j
                break
    if end < 0:
        raise SystemExit('ERR cannot find the end of %s' % name)
    return json.loads(t[s:end + 1])


E = const_json('ESUP')
R = const_json('ERCA')
print('ESUP: %s' % E['src'][:70])
print('ERCA: %s' % R['src'][:70])
ck(E['asof'] == '2026-12-29', 'ESUP asof %s' % E['asof'])
mos = sorted({r['mo'] for r in E['rows']})
ck(mos[0] == '2024-08' and mos[-1] == '2026-12', 'ESUP months %s..%s (%d)' % (mos[0], mos[-1], len(mos)))
tot = {k: sum(r.get(k, 0) for r in E['rows']) for k in ('f', 'o', 'm')}
ck(tot == {'f': 70181, 'o': 47943, 'm': 153}, 'ESUP visit totals %s' % tot)
per = {}
for r in E['rows']:
    z = per.setdefault(r['mo'], [0, 0, 0])
    z[0] += r.get('f', 0); z[1] += r.get('o', 0); z[2] += r.get('m', 0)
ck(per.get('2026-12') == [3068, 3845, 90], 'ESUP 2026-12 fixed/outreach/mobile %s' % per.get('2026-12'))
ck(len({r['ed'] for r in E['rows']}) == 37, 'ESUP districts %d' % len({r['ed'] for r in E['rows']}))
ck(len({r['dv'] for r in E['rows']}) == 7, 'ESUP divisions %d' % len({r['dv'] for r in E['rows']}))
orgs = set()
for r in E['rows']:
    orgs |= set(r['ag'])
ck('GOVT' in orgs, 'ESUP keeps the GOVT organisation label')

rv = sum(r['v'] for r in R['rows'])
kk = sum(r['k'] for r in R['rows'])
ck(rv == 120152 and kk == 1111628, 'ERCA district rows %s visits / %s children' % (format(rv, ','), format(kk, ',')))
rmos = sorted({r['mo'] for r in R['rows']})
ck(R['mos'] == rmos, 'ERCA mos list matches the row months (%d)' % len(rmos))
ck(len({(r[0], r[1]) for r in R['um']}) == len(R['um']), 'ERCA um keys are unique (%s rows)' % format(len(R['um']), ','))
ck(all(0 <= r[1] < len(R['u']) for r in R['um']), 'ERCA um UC indexes are in range')
ck(len(R['um']) <= len(R['u']) * len(R['mos']), 'ERCA um rows within the UC x month grid')
# the UC x month grain must re-sum to the whole-period UC table exactly
chk = [[0] * 5 for _ in R['u']]
for r in R['um']:
    for i in range(5):
        chk[r[1]][i] += r[2 + i]
badn = [i for i, g in enumerate(chk) if g != R['u'][i][2:7]]
ck(not badn, 'ERCA um grain re-sums to every UC row (%d UCs, %d mismatches)' % (len(R['u']), len(badn)))
gv = rv - sum(r[2] for r in R['u'])
gk = kk - sum(r[3] for r in R['u'])
# The UC register is keyed on the UC cell of each visit row, so a visit filed with that cell blank
# counts in its district-month row and has no UC row to land in. That split - not a dropped district
# - is the whole difference between the two grains, so replay the parse cache and prove it instead of
# waving at a tolerance. 29-Dec: 21 visits / 155 children, all in Feb and Jul 2025, and the identical
# 21/155 sat in the committed payload before this round.
ck(gv >= 0 and gk >= 0, 'ERCA UC register does not exceed the district rows (%s visits / %s children)'
   % (format(gv, ','), format(gk, ',')))
ck(gv * 1000 <= rv and gk * 1000 <= kk, 'ERCA UC register covers 99.9%%+ of both grains (%s / %s short)'
   % (format(gv, ','), format(gk, ',')))
try:
    sys.path.insert(0, HERE)
    import _epicache
    import extract_rca as X
    import srcutil
    cache = X.load_cache()
    by = {}
    for rec in srcutil.discover(srcutil.load_sources()['auto'][X.DS]):
        for key, v in cache.get(srcutil.file_id(rec), {}).items():
            by.setdefault(key, v)
    mv = sum(v[0] - sum(u[0] for u in v[-1].values()) for v in by.values())
    mk = sum(v[1] - sum(u[1] for u in v[-1].values()) for v in by.values())
    ck((mv, mk) == (gv, gk), 'ERCA UC-blank visits account for the whole gap (%s visits / %s children, '
                             '%d of %d month-districts)'
       % (format(mv, ','), format(mk, ','), sum(1 for v in by.values() if v[0] != sum(u[0] for u in v[-1].values())), len(by)))
except Exception as e:  # cache absent or not yet streamed - the coverage bound above still gates
    print('  --  cache replay skipped (%s); bound above still applies' % type(e).__name__)
print('  ERCA months %s..%s, %d UCs, %d UC-months' % (R['mos'][0], R['mos'][-1], len(R['u']), len(R['um'])))

# ---- PII sweep on the two payloads ----
PII = re.compile(r'"(NAME|CNIC|USERNAME|Vaccinator|LHV|Observer|EPID|Epid #|ADDRESS|EPID|LABNO)"\s*:', re.I)
for nm, blob in (('ESUP', json.dumps(E)), ('ERCA', json.dumps(R))):
    m = PII.search(blob)
    ck(m is None, '%s carries no person-level field%s' % (nm, (' -> ' + m.group(0)) if m else ''))

print('\n%s' % ('GATE PASSED' if not bad else 'GATE FAILED: %d' % len(bad)))
for b in bad:
    print('  - %s' % b)
sys.exit(1 if bad else 0)
