# -*- coding: utf-8 -*-
"""Diff the 29-Dec WPV1 UC-wise line list (2018-2026) against the embedded WPVH / WPVAN
consts at UC-code grain, with a documented spelling-alias rule. Read-only."""
import re, json, os, collections, openpyxl

SRC = r'C:\Users\HD\Downloads\WPV1 Cases linelist since 2018 to 2026.xlsx'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '_refresh', 'out', 'wpvll_diff_1229.json')


def grab(html, name):
    m = re.search(r'\nconst ' + re.escape(name) + r'\s*=\s*', html)
    i = m.end(); depth = 0
    for j in range(i, len(html)):
        c = html[j]
        if c in '[{':
            depth += 1
        elif c in ']}':
            depth -= 1
            if depth == 0:
                return json.loads(html[i:j + 1])
    raise SystemExit('unterminated ' + name)


def nz(s):
    return re.sub(r'[^A-Z0-9]+', '', str(s).upper().strip())


def lev(a, b, cap=2):
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


DMAP = {'WAZIRS': 'WAZIR-S Lower', 'WAZIRN': 'WAZIR-N', 'WAZIRSUPPER': 'WAZIR-S Upper'}
ORD = re.compile(r'^\s*\d{1,2}\s*[.\-/]?\s*')

html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8', errors='replace').read()
WPV, WPVH, WPVAN, UCREG = (grab(html, n) for n in ['WPV', 'WPVH', 'WPVAN', 'UCREG'])
wb = openpyxl.load_workbook(SRC, data_only=True)
rows = list(wb['WPV1 Cases linelist'].iter_rows(values_only=True))
hdr = [str(h).strip() for h in rows[0]]
raw = [dict(zip(hdr, r)) for r in rows[1:] if any(c not in (None, '') for c in r)]

byD = collections.defaultdict(dict)
DV = {}
for r in UCREG['r']:
    byD[nz(r[3])][nz(r[5])] = r[0]
    DV[r[0]] = r[2]

file_d = collections.Counter(nz(x['District']) for x in raw)
alias, unresolved = {}, []
for x in raw:
    dk = nz(DMAP.get(nz(x['District']), nz(x['District'])))
    uk = nz(ORD.sub('', str(x['UC Name'])))
    if uk in byD.get(dk, {}):
        continue
    cand = [k for k in byD.get(dk, {}) if lev(uk, k) <= 2]
    if len(cand) == 1:
        alias[(dk, uk)] = byD[dk][cand[0]]
    else:
        unresolved.append([dk, str(x['UC Name']), len(cand)])

recs = []
for x in raw:
    dk = nz(DMAP.get(nz(x['District']), nz(x['District'])))
    uc = str(x['UC Name']).strip()
    uk = nz(ORD.sub('', uc))
    code = byD.get(dk, {}).get(uk) or alias.get((dk, uk))
    on = str(x['Date of onset'])[:10]

    def num(v):
        s = str(v).strip() if v is not None else ''
        if s in ('', 'None'):
            return None
        if nz(s) in ('NO', 'N'):
            return 0
        if nz(s) in ('YES', 'Y'):
            return 1
        if s == '7+':
            return 7
        m = re.match(r'^(\d+)', s)
        return int(m.group(1)) if m else s
    recs.append({'e': str(x['Epid #']).strip(), 'y': str(int(x['Year'])), 'on': on, 'om': on[:7],
                 'd': dk, 'u': uc, 'c': code, 'ty': str(x['Type']).strip(),
                 'ag': num(x['Age']), 'sx': {'M': 'M', 'F': 'F', 'MALE': 'M', 'FEMALE': 'F'}.get(nz(x['Gender']), str(x['Gender'])),
                 'epi': num(x['EPI']), 'sia': num(x['SIA']), 'siap': str(x['SIA']).strip(),
                 'ipv': num(x['IPV']), 'dv': DV.get(code), 'byalias': (dk, uk) in alias})

coded = sum(1 for r in recs if r['c'])
aliased = sorted({(r['d'], r['u'], r['c']) for r in recs if r['byalias']})
disp = sorted(set((r['d'], r['u'], 'ALIAS' if r['byalias'] else ('CODED' if r['c'] else 'NONE')) for r in recs))

# --- overlap at code grain ---
hcode = collections.Counter((r['c'], r['on'][:7]) for r in WPVH if r.get('c'))
fcode = collections.Counter((r['c'], r['om']) for r in recs if r['c'])
hname = collections.Counter((nz(r['d']), nz(r['u']), r['on'][:7]) for r in WPVH)
fname = collections.Counter((r['d'], nz(ORD.sub('', r['u'])), r['om']) for r in recs)


def ovl(a, b):
    shared = sum(min(a[k], v) for k, v in b.items() if k in a)
    return {'shared': shared, 'onlyA': sum(v for k, v in a.items() if k not in b),
            'onlyB': sum(v for k, v in b.items() if k not in a), 'a': sum(a.values()), 'b': sum(b.values())}


only_h = sorted({(r['d'], r['u'], r['on'], r['c']) for r in WPVH
                 if (nz(r['d']), nz(r['u']), r['on']) not in fname})
only_f = sorted({(r['d'], r['u'], r['om'], r['c']) for r in recs
                 if (r['d'], nz(ORD.sub('', r['u'])), r['om']) not in hname})

reg_y = {str(y): sum(r['c'][k] for r in WPVAN['rows']) for k, y in enumerate(WPVAN['yrs'])}
h_y = collections.Counter(r['on'][:4] for r in WPVH)
f_y = collections.Counter(r['y'] for r in recs)

peryear = {}
for y in sorted(set(list(reg_y) + list(h_y) + list(f_y))):
    fd = collections.Counter(r['d'] for r in recs if r['y'] == y)
    rd = {r['d']: r['c'][k] for k, yy in enumerate(WPVAN['yrs']) if str(yy) == y for r in WPVAN['rows']}
    dd = sorted(set([k for k, v in fd.items() if v] + [k for k, v in rd.items() if v]),
                key=lambda s: (-max(fd.get(s, 0), rd.get(s, 0)), s))
    peryear[y] = {'file': f_y.get(y, 0), 'WPVH': h_y.get(y, 0), 'register': reg_y.get(y, 0),
                  'bydistrict': {k: [fd.get(k, 0), rd.get(k, 0)] for k in dd}}

v26 = {r['c']: r for r in WPV if r.get('c')}
agree = {'tot': 0, 'fields': collections.Counter(), 'diffs': []}
for r in recs:
    w = v26.get(r['c'])
    if r['y'] != '2026' or w is None:
        continue
    agree['tot'] += 1
    for f in ('ag', 'sx', 'sia', 'ipv'):
        a, b = w.get(f), r[f]
        if a is None or b is None:
            continue
        if a == b:
            agree['fields'][f] += 1
        else:
            agree['diffs'].append([f, r['d'], r['u'], a, b])

report = {
    'src': os.path.basename(SRC), 'rows': len(recs), 'cols': hdr,
    'type': dict(collections.Counter(r['ty'] for r in recs)),
    'fileDistricts': dict(file_d), 'mapped': DMAP,
    'alias': aliased,
    'unresolved': sorted(set((a, b) for a, b, n in unresolved if n != 1)),
    'join': {'coded': coded, 'nocode': len(recs) - coded, 'byalias': sum(1 for r in recs if r['byalias']),
             'ucdistinct_code': len(set(r['c'] for r in recs if r['c'])),
             'districts': len(set(r['d'] for r in recs)),
             'nocode_rows': sorted(set((r['d'], r['u'], r['y']) for r in recs if not r['c']))},
    'overlap_code_month': ovl(hcode, fcode), 'overlap_name_month': ovl(hname, fname),
    'only_in_WPVH': only_h, 'only_in_file': only_f,
    'peryear': peryear,
    'agree2026': {'tot': agree['tot'], 'fields': dict(agree['fields']), 'diffs': agree['diffs']},
    'profile': {
        'age': sorted(r['ag'] for r in recs if isinstance(r['ag'], int)),
        'sex': dict(collections.Counter(str(r['sx']) for r in recs)),
        'epi': dict(collections.Counter(str(r['epi']) for r in recs)),
        'sia': dict(collections.Counter(r['siap'] for r in recs)),
        'ipv': dict(collections.Counter(str(r['ipv']) for r in recs)),
        'epi0': sum(1 for r in recs if r['epi'] == 0),
        'epiBlank': sum(1 for r in recs if r['epi'] is None),
        'epi3p': sum(1 for r in recs if isinstance(r['epi'], int) and r['epi'] >= 3),
        'ageUnder2': sum(1 for r in recs if isinstance(r['ag'], int) and r['ag'] < 24),
        'age2to5': sum(1 for r in recs if isinstance(r['ag'], int) and 24 <= r['ag'] < 60),
        'age5p': sum(1 for r in recs if isinstance(r['ag'], int) and r['ag'] >= 60)},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump({'report': report, 'recs': recs}, fh, ensure_ascii=False, indent=1)
print('TYPE', report['type'])
print('ALIAS', json.dumps(aliased, ensure_ascii=False))
print('UNRESOLVED', json.dumps(report['unresolved'], ensure_ascii=False))
print('JOIN', json.dumps({k: v for k, v in report['join'].items() if k != 'nocode_rows'}, ensure_ascii=False))
print('NOCODE', json.dumps(report['join']['nocode_rows'], ensure_ascii=False))
print('OVL_CODE', report['overlap_code_month'])
print('OVL_NAME', report['overlap_name_month'])
print('ONLY_WPVH', len(only_h), json.dumps(only_h[:12], ensure_ascii=False))
print('ONLY_FILE', len(only_f), json.dumps(only_f[:12], ensure_ascii=False))
print('AGREE2026', json.dumps(report['agree2026'], ensure_ascii=False)[:700])
print('PROFILE', json.dumps({k: v for k, v in report['profile'].items() if k != 'age'}, ensure_ascii=False))
print('PY', json.dumps({y: [v['file'], v['WPVH'], v['register']] for y, v in peryear.items()}, ensure_ascii=False))
print('wrote', OUT)
